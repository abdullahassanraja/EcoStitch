import 'marketplace_moderation_screen.dart';
import 'marketplace_orders_screen.dart';
import 'dart:convert';
import 'dart:typed_data';
import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';
import '../config/api_config.dart';
import '../services/auth_service.dart';
import '../services/marketplace_service.dart';

const _categories=['Bag','Accessory','Home','Clothing'];
String _price(num value)=>'PKR ${(value/100).toStringAsFixed(2)}';
Widget _photo(Map photo,{BoxFit fit=BoxFit.cover})=>Image.network('${ApiConfig.baseUrl}${photo['url']}',headers:AuthService.headers,fit:fit,errorBuilder:(_,__,___)=>const Center(child:Icon(Icons.broken_image_outlined)));

class MarketplaceScreen extends StatefulWidget {
  const MarketplaceScreen({super.key});
  @override
  State<MarketplaceScreen> createState()=>_MarketplaceScreenState();
}
class _MarketplaceScreenState extends State<MarketplaceScreen> {
  final _query=TextEditingController();
  Map<String,dynamic>? _data;String? _error,_category,_status,_seller;
  String _sort='newest';bool _mine=false,_busy=true,_admin=false;int _page=1,_serial=0;
  @override
  void initState(){super.initState();_load();MarketplaceService.request('/moderation/access').then((value){if(mounted)setState(()=>_admin=value['is_admin']==true);}).catchError((_){ });}
  @override
  void dispose(){_query.dispose();super.dispose();}
  Future<void> _load() async {
    final serial=++_serial;setState((){_busy=true;_error=null;});
    final params={'query':_query.text.trim(),'sort':_sort,'mine':'$_mine','page':'$_page',if(_category!=null)'category':_category!,if(_mine&&_status!=null)'status':_status!,if(_seller!=null)'seller':_seller!};
    try{final data=await MarketplaceService.request('/listings?${Uri(queryParameters:params).query}');if(mounted&&serial==_serial)setState(()=>_data=data);}
    catch(e){if(mounted&&serial==_serial)setState(()=>_error=e.toString());}
    finally{if(mounted&&serial==_serial)setState(()=>_busy=false);}
  }
  Future<void> _edit([Map<String,dynamic>? listing]) async {
    final saved=await Navigator.push<bool>(context,MaterialPageRoute(builder:(_)=>MarketplaceEditor(listing:listing)));
    if(saved==true&&mounted){_mine=true;_seller=null;_status=null;_page=1;await _load();}
  }
  Future<void> _detail(Map<String,dynamic> listing) async {
    final seller=await Navigator.push<String>(context,MaterialPageRoute(builder:(_)=>MarketplaceDetail(identifier:listing['id'] as String)));
    if(!mounted)return;
    if(seller!=null){_seller=seller;_mine=false;_page=1;}
    await _load();
  }
  Future<void> _archive(Map listing) async {
    setState(()=>_busy=true);
    try{await MarketplaceService.request('/listings/${listing['id']}/status',body:{'status':listing['status']=='archived'?'draft':'archived','version':listing['version']});if(mounted)await _load();}
    catch(e){if(mounted)setState((){_error=e.toString();_busy=false;});}
  }
  @override
  Widget build(BuildContext context){
    final items=(_data?['items'] as List?)??[];
    return Scaffold(backgroundColor:const Color(0xFFFFFFFF),appBar:AppBar(title:const Text('Second-life marketplace'),actions:[IconButton(tooltip:'Orders for my listings',icon:const Icon(Icons.local_shipping_outlined),onPressed:()=>Navigator.push(context,MaterialPageRoute(builder:(_)=>const MarketplaceOrdersScreen(initialView:'sales')))),if(_admin)IconButton(tooltip:'Marketplace review',icon:const Icon(Icons.admin_panel_settings_outlined),onPressed:()=>Navigator.push(context,MaterialPageRoute(builder:(_)=>const MarketplaceModerationScreen()))),IconButton(onPressed:()=>Navigator.push(context,MaterialPageRoute(builder:(_)=>const MarketplaceOrdersScreen())),icon:const Icon(Icons.receipt_long_outlined),tooltip:'My orders'),IconButton(onPressed:_busy?null:()=>_edit(),icon:const Icon(Icons.add),tooltip:'Create listing')]),body:Center(child:ConstrainedBox(constraints:const BoxConstraints(maxWidth:1100),child:ListView(padding:const EdgeInsets.all(20),children:[
      Container(padding:const EdgeInsets.all(25),decoration:BoxDecoration(color:const Color(0xFFCCFF00),borderRadius:BorderRadius.circular(22)),child:const Column(crossAxisAlignment:CrossAxisAlignment.start,children:[Text('MADE AGAIN. LOVED AGAIN.',style:TextStyle(fontSize:26,fontWeight:FontWeight.w800,color:Color(0xFF0C0D0E))),SizedBox(height:12),Text('One-of-a-kind pieces. Thoughtfully reimagined.') ])),
      const SizedBox(height:20),Wrap(spacing:10,children:[ChoiceChip(selectedColor:const Color(0xFFCCFF00),label:const Text('Explore pieces'),selected:!_mine,onSelected:_busy?null:(_){_mine=false;_seller=null;_page=1;_load();}),ChoiceChip(selectedColor:const Color(0xFFCCFF00),label:const Text('My listings'),selected:_mine,onSelected:_busy?null:(_){_mine=true;_seller=null;_page=1;_load();})]),
      if(_seller!=null)TextButton(onPressed:_busy?null:(){_seller=null;_page=1;_load();},child:const Text('Seller collection · Show all sellers')),
      TextField(controller:_query,decoration:InputDecoration(labelText:'Search pieces',suffixIcon:IconButton(onPressed:_busy?null:(){_page=1;_load();},icon:const Icon(Icons.search))),onSubmitted:(_){_page=1;_load();}),
      Wrap(spacing:16,children:[DropdownButton<String>(hint:const Text('All categories'),value:_category,items:[const DropdownMenuItem<String>(value:null,child:Text('All categories')),for(final category in _categories)DropdownMenuItem(value:category,child:Text(category))],onChanged:_busy?null:(v){_category=v;_page=1;_load();}),DropdownButton<String>(value:_sort,items:const [DropdownMenuItem(value:'newest',child:Text('Newest')),DropdownMenuItem(value:'price_asc',child:Text('Price: low to high')),DropdownMenuItem(value:'price_desc',child:Text('Price: high to low'))],onChanged:_busy?null:(v){if(v!=null){_sort=v;_page=1;_load();}}),if(_mine)DropdownButton<String>(value:_status,hint:const Text('All statuses'),items:[const DropdownMenuItem<String>(value:null,child:Text('All statuses')),for(final status in ['draft','published','archived'])DropdownMenuItem(value:status,child:Text(status))],onChanged:_busy?null:(v){_status=v;_page=1;_load();})]),
      if(_busy)const LinearProgressIndicator(),
      if(_error!=null)Text(_error!,style:const TextStyle(color:Colors.red)),
      const SizedBox(height:16),Text('${_data?['total']??0} pieces · Prices in PKR'),const SizedBox(height:12),
      if(items.isEmpty&&!_busy)const Padding(padding:EdgeInsets.all(35),child:Text('No pieces here yet. Create a listing or try another search.')),
      LayoutBuilder(builder:(context,constraints)=>GridView.builder(shrinkWrap:true,physics:const NeverScrollableScrollPhysics(),gridDelegate:SliverGridDelegateWithFixedCrossAxisCount(crossAxisCount:constraints.maxWidth>850?3:constraints.maxWidth>500?2:1,mainAxisExtent:_mine?400:350,crossAxisSpacing:16,mainAxisSpacing:16),itemCount:items.length,itemBuilder:(context,index){final item=Map<String,dynamic>.from(items[index]);return Card(color:const Color(0xFFFFFFFF),clipBehavior:Clip.antiAlias,child:Column(crossAxisAlignment:CrossAxisAlignment.start,children:[Expanded(child:InkWell(onTap:()=>_detail(item),child:SizedBox(width:double.infinity,child:(item['photos'] as List).isEmpty?const Center(child:Icon(Icons.eco_outlined,size:50)):_photo(Map<String,dynamic>.from(item['photos'][0]))))),Padding(padding:const EdgeInsets.all(14),child:Column(crossAxisAlignment:CrossAxisAlignment.start,children:[Text(item['title'] as String,maxLines:2,overflow:TextOverflow.ellipsis,style:const TextStyle(fontWeight:FontWeight.w800,fontSize:16)),Text(_price(item['price_minor'] as num)),Text('${item['available_stock']} available',style:const TextStyle(fontSize:11)),Text('Made by ${item['seller']['name']}',style:const TextStyle(fontSize:11)),if(_mine)Wrap(spacing:12,crossAxisAlignment:WrapCrossAlignment.center,children:[Text(item['status'] as String,style:const TextStyle(fontSize:11)),TextButton(onPressed:_busy||item['status']=='archived'?null:()=>_edit(item),child:const Text('Edit')),TextButton(onPressed:_busy?null:()=>_archive(item),child:Text(item['status']=='archived'?'Restore draft':'Archive'))])]))]));})),
      const SizedBox(height:20),Row(mainAxisAlignment:MainAxisAlignment.center,children:[IconButton(onPressed:_busy||_page==1?null:(){_page--;_load();},icon:const Icon(Icons.chevron_left)),Text('Page $_page'),IconButton(onPressed:_busy||_data?['has_more']!=true?null:(){_page++;_load();},icon:const Icon(Icons.chevron_right))]),
    ]))));
  }
}

class MarketplaceDetail extends StatefulWidget {
  final String identifier;
  const MarketplaceDetail({super.key,required this.identifier});
  @override
  State<MarketplaceDetail> createState()=>_MarketplaceDetailState();
}
class _MarketplaceDetailState extends State<MarketplaceDetail> {
  late Future<Map<String,dynamic>> _future;
  @override
  void initState(){super.initState();_future=MarketplaceService.request('/listings/${widget.identifier}');}
  @override
  Widget build(BuildContext context)=>Scaffold(appBar:AppBar(title:const Text('Product details')),body:FutureBuilder<Map<String,dynamic>>(future:_future,builder:(context,snapshot){
    if(snapshot.hasError)return Center(child:Text(snapshot.error.toString()));if(!snapshot.hasData)return const Center(child:CircularProgressIndicator());final item=snapshot.data!;
    return Center(child:ConstrainedBox(constraints:const BoxConstraints(maxWidth:760),child:ListView(padding:const EdgeInsets.all(24),children:[for(final photo in item['photos'])Padding(padding:const EdgeInsets.only(bottom:12),child:AspectRatio(aspectRatio:1.3,child:_photo(Map<String,dynamic>.from(photo),fit:BoxFit.contain))),Text(item['title'] as String,style:const TextStyle(fontSize:30,fontWeight:FontWeight.w800)),Text(_price(item['price_minor'] as num),style:const TextStyle(fontSize:23)),const SizedBox(height:18),Text(item['description'] as String),const SizedBox(height:20),if(item['status']=='published')OutlinedButton(style:OutlinedButton.styleFrom(foregroundColor:const Color(0xFF0C0D0E)),onPressed:()=>Navigator.pop(context,item['seller']['id'] as String),child:Text('Made by ${item['seller']['name']} · View collection')),Text('Delivery: ${_price(item['delivery_fee_minor'] as num)} per order'),Text('${item['available_stock']} available'),if(item['is_owner']!=true&&item['status']=='published')FilledButton(style:FilledButton.styleFrom(backgroundColor:const Color(0xFF0C0D0E)),onPressed:(item['available_stock'] as int)<1?null:()async{final orderId=await Navigator.push<String>(context,MaterialPageRoute(builder:(_)=>CheckoutScreen(listing:item)));if(orderId!=null&&mounted){await Navigator.push(context,MaterialPageRoute(builder:(_)=>MarketplaceOrderDetail(identifier:orderId)));if(mounted)setState(()=>_future=MarketplaceService.request('/listings/${widget.identifier}'));}},child:Text((item['available_stock'] as int)>0?'Order · Cash on delivery':'Sold out')),if(item['moderation_hidden']==1)Text('Hidden by admin: ${item['moderation_reason']}'),if(item['is_owner']!=true&&item['status']=='published')TextButton(onPressed:()=>Navigator.push(context,MaterialPageRoute(builder:(_)=>ListingReportScreen(identifier:item['id'] as String,title:item['title'] as String))),child:const Text('Report listing')),if(item['is_owner']==true&&item['status']!='archived')TextButton(onPressed:()async{final changed=await Navigator.push<bool>(context,MaterialPageRoute(builder:(_)=>MarketplaceEditor(listing:item)));if(changed==true&&mounted)setState(()=>_future=MarketplaceService.request('/listings/${widget.identifier}'));},child:const Text('Edit this listing'))])));
  }));
}

class MarketplaceEditor extends StatefulWidget {
  final Map<String,dynamic>? listing;
  const MarketplaceEditor({super.key,this.listing});
  @override
  State<MarketplaceEditor> createState()=>_MarketplaceEditorState();
}
class _MarketplaceEditorState extends State<MarketplaceEditor> {
  late final TextEditingController _title,_description,_price,_stock,_delivery;
  late String _category;List<XFile> _images=[];bool _busy=false;String? _error;
  @override
  void initState(){super.initState();final item=widget.listing;_title=TextEditingController(text:item?['title'] as String? ?? '');_description=TextEditingController(text:item?['description'] as String? ?? '');_price=TextEditingController(text:item==null?'':((item['price_minor'] as num)/100).toStringAsFixed(2));_category=item?['category'] as String? ?? 'Bag';_stock=TextEditingController(text:'${item?['available_stock']??1}');_delivery=TextEditingController(text:((item?['delivery_fee_minor'] as num? ?? 0)/100).toStringAsFixed(2));}
  @override
  void dispose(){_title.dispose();_description.dispose();_price.dispose();_stock.dispose();_delivery.dispose();super.dispose();}
  Future<void> _pick() async {
    final images=await ImagePicker().pickMultiImage(maxWidth:1600,maxHeight:1600,imageQuality:88);
    if(!mounted)return;
    if(images.length>4){setState(()=>_error='Choose at most 4 photos.');return;}
    if(images.isNotEmpty)setState(()=>_images=images);
  }
  Future<void> _save(String status) async {
    if(_busy)return;setState((){_busy=true;_error=null;});
    try{
      final text=_price.text.trim();if(!RegExp(r'^\d+(\.\d{1,2})?$').hasMatch(text))throw Exception('Use a price with at most 2 decimal places.');
      final parts=text.split('.');final price=int.parse(parts[0])*100+int.parse(parts.length==1?'0':parts[1].padRight(2,'0'));
      final images=<String>[];for(final file in _images){final bytes=await file.readAsBytes();if(bytes.length>6000000)throw Exception('Each photo must be at most 6 MB.');images.add(base64Encode(bytes));}
      final payload=<String,dynamic>{'title':_title.text.trim(),'description':_description.text.trim(),'category':_category,'price_minor':price,'available_stock':int.parse(_stock.text),'delivery_fee_minor':(double.parse(_delivery.text)*100).round(),'status':status,'images':images,if(widget.listing!=null)'version':widget.listing!['version']};
      await MarketplaceService.request('/listings${widget.listing==null?'':'/${widget.listing!['id']}'}',method:widget.listing==null?'POST':'PUT',body:payload);
      if(mounted)Navigator.pop(context,true);
    }catch(e){if(mounted)setState(()=>_error=e.toString());}
    finally{if(mounted)setState(()=>_busy=false);}
  }
  @override
  Widget build(BuildContext context)=>PopScope(canPop:!_busy,child:Scaffold(appBar:AppBar(title:Text(widget.listing==null?'Create listing':'Edit listing')),body:Center(child:ConstrainedBox(constraints:const BoxConstraints(maxWidth:600),child:ListView(padding:const EdgeInsets.all(24),children:[
    const Text('Show the finished product you’re offering. Publishing shares these photos and your seller name. Your garment projects stay private.'),
    TextField(controller:_title,maxLength:100,decoration:const InputDecoration(labelText:'Title')),
    TextField(controller:_description,maxLength:2000,minLines:3,maxLines:6,decoration:const InputDecoration(labelText:'Description')),
    DropdownButtonFormField<String>(value:_category,items:[for(final category in _categories)DropdownMenuItem(value:category,child:Text(category))],onChanged:_busy?null:(v){if(v!=null)setState(()=>_category=v);},decoration:const InputDecoration(labelText:'Category')),
    TextField(controller:_price,keyboardType:const TextInputType.numberWithOptions(decimal:true),decoration:const InputDecoration(labelText:'Price (PKR)')),
    TextField(controller:_stock,keyboardType:TextInputType.number,decoration:const InputDecoration(labelText:'Available units',helperText:'Excludes units already reserved by orders')),
    TextField(controller:_delivery,keyboardType:const TextInputType.numberWithOptions(decimal:true),decoration:const InputDecoration(labelText:'Delivery fee per order (PKR)',helperText:'Enter 0 for free delivery')),
    const SizedBox(height:16),OutlinedButton.icon(onPressed:_busy?null:_pick,icon:const Icon(Icons.add_photo_alternate_outlined),label:Text(_images.isEmpty?'Add product photos':'${_images.length} new photos selected')),
    const Text('Up to 4 photos, 6 MB each. New photos replace the existing photo set.'),
    if(_images.isEmpty&&widget.listing!=null)Wrap(spacing:8,children:[for(final photo in widget.listing!['photos'])SizedBox(width:90,height:90,child:_photo(Map<String,dynamic>.from(photo)))]),
    if(_images.isNotEmpty)Wrap(spacing:8,children:[for(final file in _images)SizedBox(width:90,height:90,child:FutureBuilder<Uint8List>(future:file.readAsBytes(),builder:(context,snapshot)=>snapshot.hasData?Image.memory(snapshot.data!,fit:BoxFit.cover):const CircularProgressIndicator()))]),
    if(_error!=null)Padding(padding:const EdgeInsets.symmetric(vertical:14),child:Text(_error!,style:const TextStyle(color:Colors.red))),
    if(_busy)const LinearProgressIndicator(),const SizedBox(height:20),Wrap(spacing:12,children:[OutlinedButton(style:OutlinedButton.styleFrom(foregroundColor:const Color(0xFF0C0D0E)),onPressed:_busy?null:()=>_save('draft'),child:const Text('Save draft')),FilledButton(style:FilledButton.styleFrom(backgroundColor:const Color(0xFF0C0D0E)),onPressed:_busy?null:()=>_save('published'),child:const Text('Publish listing'))]),
  ])))));
}
