import 'package:flutter/material.dart';
import '../config/api_config.dart';
import '../services/auth_service.dart';
import '../services/marketplace_service.dart';

class ListingReportScreen extends StatefulWidget {
  final String identifier,title;
  const ListingReportScreen({super.key,required this.identifier,required this.title});
  @override
  State<ListingReportScreen> createState()=>_ListingReportState();
}
class _ListingReportState extends State<ListingReportScreen> {
  final _details=TextEditingController();String _reason='misleading';bool _busy=false;String? _message;bool _sent=false;
  @override
  void dispose(){_details.dispose();super.dispose();}
  Future<void> _send()async{setState(()=>_busy=true);try{final result=await MarketplaceService.request('/listings/${widget.identifier}/reports',body:{'reason':_reason,'details':_details.text});if(mounted)setState((){_sent=true;_message=result['message'] as String;});}catch(e){if(mounted)setState(()=>_message=e.toString());}finally{if(mounted)setState(()=>_busy=false);}}
  @override
  Widget build(BuildContext context)=>Scaffold(appBar:AppBar(title:const Text('Report listing')),body:Center(child:ConstrainedBox(constraints:const BoxConstraints(maxWidth:600),child:ListView(padding:const EdgeInsets.all(24),children:[
    Text(widget.title,style:const TextStyle(fontSize:23,fontWeight:FontWeight.w700)),const SizedBox(height:20),
    if(!_sent)...[DropdownButtonFormField<String>(value:_reason,decoration:const InputDecoration(labelText:'Reason'),items:const [DropdownMenuItem(value:'misleading',child:Text('Misleading listing')),DropdownMenuItem(value:'prohibited',child:Text('Prohibited content')),DropdownMenuItem(value:'harassment',child:Text('Harassment')),DropdownMenuItem(value:'other',child:Text('Other concern'))],onChanged:_busy?null:(value){if(value!=null)setState(()=>_reason=value);}),
      TextField(controller:_details,enabled:!_busy,maxLength:1000,minLines:3,maxLines:6,decoration:const InputDecoration(labelText:'Details (optional)')),
      const Text('Reports go to the review team and do not automatically hide listings.'),const SizedBox(height:18),FilledButton(onPressed:_busy?null:_send,child:Text(_busy?'Sending…':'Send report'))],
    if(_message!=null)Padding(padding:const EdgeInsets.only(top:18),child:Text(_message!)),if(_sent)TextButton(onPressed:()=>Navigator.pop(context),child:const Text('Done')),
  ]))));
}

class MarketplaceModerationScreen extends StatefulWidget {
  const MarketplaceModerationScreen({super.key});
  @override
  State<MarketplaceModerationScreen> createState()=>_ModerationState();
}
class _ModerationState extends State<MarketplaceModerationScreen> {
  String _view='reports';int _page=1,_serial=0;bool _busy=false;Map<String,dynamic>? _data;String? _error;
  @override
  void initState(){super.initState();_load();}
  Future<void> _load()async{final serial=++_serial;setState((){_busy=true;_error=null;});try{final path=_view=='reports'?'/moderation/reports?status=open&page=$_page':'/moderation/listings?hidden=${_view=='hidden'}&page=$_page';final result=await MarketplaceService.request(path);if(mounted&&serial==_serial)setState(()=>_data=result);}catch(e){if(mounted&&serial==_serial)setState(()=>_error=e.toString());}finally{if(mounted&&serial==_serial)setState(()=>_busy=false);}}
  Future<String?> _note(String title)async{
    final controller=TextEditingController();
    final note=await showDialog<String>(context:context,builder:(dialogContext)=>AlertDialog(title:Text(title),content:TextField(controller:controller,maxLength:1000,minLines:2,maxLines:5,decoration:const InputDecoration(labelText:'Review reason (at least 5 characters)')),actions:[TextButton(onPressed:()=>Navigator.pop(dialogContext),child:const Text('Cancel')),TextButton(onPressed:(){if(controller.text.trim().length>=5)Navigator.pop(dialogContext,controller.text.trim());},child:const Text('Save decision'))]));
    controller.dispose();return note;
  }
  Future<void> _review(Map report,String status)async{final note=await _note(status=='dismissed'?'Dismiss report':'Mark reviewed');if(note==null||!mounted)return;try{await MarketplaceService.request('/moderation/reports/${report['id']}/review',body:{'status':status,'note':note,'version':report['version']});await _load();}catch(e){if(mounted)setState(()=>_error=e.toString());}}
  Future<void> _listing(String id)async{
    try{final listing=await MarketplaceService.request('/moderation/listings/$id');if(!mounted)return;
      final changed=await Navigator.push<bool>(context,MaterialPageRoute(builder:(_)=>_ModerationListing(listing:listing)));if(changed==true&&mounted)await _load();
    }catch(e){if(mounted)setState(()=>_error=e.toString());}
  }
  @override
  Widget build(BuildContext context)=>Scaffold(appBar:AppBar(title:const Text('Marketplace review')),body:Center(child:ConstrainedBox(constraints:const BoxConstraints(maxWidth:800),child:ListView(padding:const EdgeInsets.all(20),children:[
    Wrap(spacing:8,children:[for(final entry in {'reports':'Open reports','published':'Published listings','hidden':'Hidden listings'}.entries)ChoiceChip(label:Text(entry.value),selected:_view==entry.key,onSelected:_busy?null:(_){_view=entry.key;_page=1;_load();})]),
    if(_busy)const LinearProgressIndicator(),if(_error!=null)Text(_error!,style:const TextStyle(color:Colors.red)),
    if(!_busy&&(_data?['items'] as List? ?? []).isEmpty)const Padding(padding:EdgeInsets.all(24),child:Text('No items in this view.')),
    for(final item in (_data?['items'] as List? ?? []))Card(child:Padding(padding:const EdgeInsets.all(18),child:Column(crossAxisAlignment:CrossAxisAlignment.start,children:[
      Text((item['title_snapshot']??item['title']) as String,style:const TextStyle(fontSize:20,fontWeight:FontWeight.w700)),const SizedBox(height:10),
      Text((_view=='reports'?item['reason']:item['description']) as String),if(_view=='reports')Text(item['details'] as String),if(item['moderation_reason']!=null)Text('Review reason: ${item['moderation_reason']}'),
      TextButton(onPressed:_busy?null:()=>_listing((item['listing_id']??item['id']) as String),child:const Text('Review listing')),
      if(_view=='reports')Wrap(spacing:8,children:[TextButton(onPressed:_busy?null:()=>_review(item,'reviewed'),child:const Text('Reviewed')),TextButton(onPressed:_busy?null:()=>_review(item,'dismissed'),child:const Text('Dismiss'))]),
    ]))),
    Row(mainAxisAlignment:MainAxisAlignment.spaceBetween,children:[TextButton(onPressed:_busy||_page==1?null:(){_page--;_load();},child:const Text('Previous')),Text('Page $_page'),TextButton(onPressed:_busy||_data?['has_more']!=true?null:(){_page++;_load();},child:const Text('Next'))]),
  ]))));
}

class _ModerationListing extends StatefulWidget {
  final Map<String,dynamic> listing;
  const _ModerationListing({required this.listing});
  @override
  State<_ModerationListing> createState()=>_ModerationListingState();
}
class _ModerationListingState extends State<_ModerationListing> {
  final _note=TextEditingController();bool _busy=false;String? _error;
  @override
  void dispose(){_note.dispose();super.dispose();}
  Future<void> _save()async{if(_note.text.trim().length<5){setState(()=>_error='Add a reason of at least five characters.');return;}setState(()=>_busy=true);try{await MarketplaceService.request('/moderation/listings/${widget.listing['id']}/visibility',body:{'hidden':widget.listing['moderation_hidden']!=1,'note':_note.text.trim(),'version':widget.listing['version']});if(mounted)Navigator.pop(context,true);}catch(e){if(mounted)setState(()=>_error=e.toString());}finally{if(mounted)setState(()=>_busy=false);}}
  @override
  Widget build(BuildContext context){final item=widget.listing;final hidden=item['moderation_hidden']==1;return Scaffold(appBar:AppBar(title:const Text('Review listing')),body:ListView(padding:const EdgeInsets.all(24),children:[
    Text(item['title'] as String,style:const TextStyle(fontSize:25,fontWeight:FontWeight.w700)),Text(item['description'] as String),
    for(final photo in item['photos'] as List)Padding(padding:const EdgeInsets.symmetric(vertical:12),child:Image.network('${ApiConfig.baseUrl}${photo['url']}',headers:AuthService.headers,height:230,fit:BoxFit.contain)),
    for(final event in item['moderation_events'] as List)ListTile(title:Text(event['action'] as String),subtitle:Text('${event['note']} · ${event['created_at']}')),
    if(hidden||item['status']=='published')...[Text(hidden?'Restoring returns a private draft for the seller to review.':'Hiding blocks discovery and new orders; existing orders remain available.'),TextField(controller:_note,enabled:!_busy,maxLength:1000,minLines:2,maxLines:4,decoration:const InputDecoration(labelText:'Moderation reason')),if(_error!=null)Text(_error!,style:const TextStyle(color:Colors.red)),FilledButton(onPressed:_busy?null:_save,child:Text(hidden?'Restore to seller draft':'Hide listing'))],
  ]));}
}
