import 'package:flutter/material.dart';
import 'package:uuid/uuid.dart';
import '../config/api_config.dart';
import '../services/auth_service.dart';
import '../services/marketplace_service.dart';

String _money(num n)=>'PKR ${(n/100).toStringAsFixed(2)}';
String _status(String s)=>{'pending':'Awaiting seller confirmation','confirmed':'Confirmed','dispatched':'Dispatched','delivered':'Delivered','cancelled':'Cancelled','rejected':'Declined by seller'}[s]??s;

class CheckoutScreen extends StatefulWidget {
  final Map<String,dynamic> listing;
  const CheckoutScreen({super.key,required this.listing});
  @override
  State<CheckoutScreen> createState()=>_CheckoutScreenState();
}
class _CheckoutScreenState extends State<CheckoutScreen> {
  final _name=TextEditingController(text:AuthService.instance.user?['name'] as String? ?? ''),_phone=TextEditingController(),_address=TextEditingController(),_city=TextEditingController(),_postal=TextEditingController();
  final _key=const Uuid().v4();int _quantity=1;bool _busy=false;String? _error;
  @override
  void dispose(){_name.dispose();_phone.dispose();_address.dispose();_city.dispose();_postal.dispose();super.dispose();}
  Future<void> _place() async {
    if(_busy)return;setState((){_busy=true;_error=null;});
    try{
      final result=await MarketplaceService.request('/orders',method:'POST',body:{'listing_id':widget.listing['id'],'listing_version':widget.listing['version'],'quantity':_quantity,'idempotency_key':_key,'delivery':{'full_name':_name.text.trim(),'phone':_phone.text.trim(),'address':_address.text.trim(),'city':_city.text.trim(),'postal_code':_postal.text.trim(),'country':'Pakistan'}});
      if(mounted)Navigator.pop(context,result['id'] as String);
    }catch(e){if(mounted)setState(()=>_error=e.toString());}
    finally{if(mounted)setState(()=>_busy=false);}
  }
  @override
  Widget build(BuildContext context){
    final item=widget.listing,total=(item['price_minor'] as num)*_quantity+(item['delivery_fee_minor'] as num);
    return PopScope(canPop:!_busy,child:Scaffold(appBar:AppBar(title:const Text('Cash on delivery')),body:Center(child:ConstrainedBox(constraints:const BoxConstraints(maxWidth:560),child:ListView(padding:const EdgeInsets.all(24),children:[
      Text(item['title'] as String,style:const TextStyle(fontSize:25,fontWeight:FontWeight.w800)),
      DropdownButton<int>(value:_quantity,items:[for(var i=1;i<=(item['available_stock'] as int)&&i<=99;i++)DropdownMenuItem(value:i,child:Text('Quantity: $i'))],onChanged:_busy?null:(v){if(v!=null)setState(()=>_quantity=v);}),
      Container(padding:const EdgeInsets.all(18),decoration:BoxDecoration(color:const Color(0xFFCCFF00),borderRadius:BorderRadius.circular(16)),child:Column(crossAxisAlignment:CrossAxisAlignment.start,children:[Text('$_quantity × ${_money(item['price_minor'] as num)}'),Text('Delivery: ${_money(item['delivery_fee_minor'] as num)}'),Text('Total due on delivery: ${_money(total)}',style:const TextStyle(fontWeight:FontWeight.w800))])),
      const SizedBox(height:15),const Text('Pay when your order arrives. Delivery details are shared only with the seller. Delivery within Pakistan; the seller arranges fulfilment.'),
      TextField(enabled:!_busy,controller:_name,autofillHints:const [AutofillHints.name],decoration:const InputDecoration(labelText:'Full name')),
      TextField(enabled:!_busy,controller:_phone,keyboardType:TextInputType.phone,decoration:const InputDecoration(labelText:'Phone number')),
      TextField(enabled:!_busy,controller:_address,minLines:2,maxLines:4,decoration:const InputDecoration(labelText:'Street address')),
      TextField(enabled:!_busy,controller:_city,decoration:const InputDecoration(labelText:'City')),
      TextField(enabled:!_busy,controller:_postal,decoration:const InputDecoration(labelText:'Postal code (optional)')),
      if(_error!=null)Text(_error!,style:const TextStyle(color:Colors.red)),const SizedBox(height:20),FilledButton(style:FilledButton.styleFrom(backgroundColor:const Color(0xFF0C0D0E)),onPressed:_busy?null:_place,child:Text(_busy?'Placing order…':'Place cash-on-delivery order')),
    ])))));
  }
}

class MarketplaceOrdersScreen extends StatefulWidget {
  final String initialView;
  const MarketplaceOrdersScreen({super.key,this.initialView='purchases'});
  @override
  State<MarketplaceOrdersScreen> createState()=>_MarketplaceOrdersScreenState();
}
class _MarketplaceOrdersScreenState extends State<MarketplaceOrdersScreen> {
  Map<String,dynamic>? _data;bool _busy=true;String _view='purchases';String? _filter,_error;int _page=1,_serial=0;
  @override
  void initState(){super.initState();_view=widget.initialView;_load();}
  Future<void> _load() async {
    final serial=++_serial;setState((){_busy=true;_error=null;});
    final params={'view':_view,'page':'$_page',if(_filter!=null)'status':_filter!};
    try{final data=await MarketplaceService.request('/orders?${Uri(queryParameters:params).query}');if(mounted&&serial==_serial)setState(()=>_data=data);}
    catch(e){if(mounted&&serial==_serial)setState(()=>_error=e.toString());}
    finally{if(mounted&&serial==_serial)setState(()=>_busy=false);}
  }
  @override
  Widget build(BuildContext context)=>Scaffold(appBar:AppBar(title:Text(_view=='sales'?'Orders for your listings':'Your purchases'),actions:[IconButton(onPressed:_busy?null:_load,icon:const Icon(Icons.refresh),tooltip:'Refresh orders')]),body:Center(child:ConstrainedBox(constraints:const BoxConstraints(maxWidth:720),child:ListView(padding:const EdgeInsets.all(20),children:[
    Wrap(spacing:12,children:[ChoiceChip(selectedColor:const Color(0xFFCCFF00),label:const Text('My purchases'),selected:_view=='purchases',onSelected:_busy?null:(_){_view='purchases';_page=1;_filter=null;_load();}),ChoiceChip(selectedColor:const Color(0xFFCCFF00),label:const Text('My sales'),selected:_view=='sales',onSelected:_busy?null:(_){_view='sales';_page=1;_filter=null;_load();})]),
    DropdownButton<String>(value:_filter,hint:const Text('All statuses'),items:[const DropdownMenuItem<String>(value:null,child:Text('All statuses')),for(final s in ['pending','confirmed','dispatched','delivered','cancelled','rejected'])DropdownMenuItem(value:s,child:Text(_status(s)))],onChanged:_busy?null:(v){_filter=v;_page=1;_load();}),
    if(_busy)const LinearProgressIndicator(),if(_error!=null)Text(_error!),
    if(_data!=null&&(_data!['items'] as List).isEmpty&&!_busy)const Padding(padding:EdgeInsets.all(30),child:Text('No orders match this view yet.')),
    for(final item in (_data?['items'] as List?)??[])Card(child:ListTile(title:Text(item['product']['title'] as String),subtitle:Text('${_status(item['status'] as String)} · ${_money(item['total_minor'] as num)}'),trailing:const Icon(Icons.chevron_right),onTap:()async{await Navigator.push(context,MaterialPageRoute(builder:(_)=>MarketplaceOrderDetail(identifier:item['id'] as String)));if(mounted)await _load();})),
    Row(mainAxisAlignment:MainAxisAlignment.center,children:[IconButton(onPressed:_busy||_page==1?null:(){_page--;_load();},icon:const Icon(Icons.chevron_left)),Text('Page $_page'),IconButton(onPressed:_busy||_data?['has_more']!=true?null:(){_page++;_load();},icon:const Icon(Icons.chevron_right))]),
  ]))));
}

class MarketplaceOrderDetail extends StatefulWidget {
  final String identifier;
  const MarketplaceOrderDetail({super.key,required this.identifier});
  @override
  State<MarketplaceOrderDetail> createState()=>_MarketplaceOrderDetailState();
}
class _MarketplaceOrderDetailState extends State<MarketplaceOrderDetail> {
  Map<String,dynamic>? _data;String? _error;bool _busy=true,_collected=false;
  final _carrier=TextEditingController(),_tracking=TextEditingController();
  @override
  void initState(){super.initState();_load();}
  @override
  void dispose(){_carrier.dispose();_tracking.dispose();super.dispose();}
  Future<void> _load() async {
    try{final data=await MarketplaceService.request('/orders/${widget.identifier}');if(mounted)setState(()=>_data=data);}
    catch(e){if(mounted)setState(()=>_error=e.toString());}
    finally{if(mounted)setState(()=>_busy=false);}
  }
  Future<void> _act(String action) async {
    if(action=='deliver'&&!_collected){setState(()=>_error='Confirm delivery and cash collection first.');return;}
    setState((){_busy=true;_error=null;});
    try{await MarketplaceService.request('/orders/${widget.identifier}/status',method:'POST',body:{'action':action,'version':_data!['version'],'carrier':_carrier.text,'tracking_reference':_tracking.text,'cod_collected':_collected});await _load();}
    catch(e){if(mounted)setState((){_error=e.toString();_busy=false;});}
  }
  @override
  Widget build(BuildContext context){
    final data=_data,actions=(data?['allowed_actions'] as List?)??[];
    return Scaffold(appBar:AppBar(title:const Text('Order details')),body:Center(child:ConstrainedBox(constraints:const BoxConstraints(maxWidth:650),child:ListView(padding:const EdgeInsets.all(24),children:[
      if(_busy)const LinearProgressIndicator(),if(_error!=null)Text(_error!,style:const TextStyle(color:Colors.red)),
      if(data!=null)...[
        Text(data['product']['title'] as String,style:const TextStyle(fontSize:27,fontWeight:FontWeight.w800)),Text(_status(data['status'] as String)),
        if(data['product']['photo_url']!=null)SizedBox(height:220,child:Image.network('${ApiConfig.baseUrl}${data['product']['photo_url']}',headers:AuthService.headers,fit:BoxFit.contain)),
        Text('${data['quantity']} × ${_money(data['unit_price_minor'] as num)} + delivery ${_money(data['delivery_fee_minor'] as num)}'),Text('Total: ${_money(data['total_minor'] as num)}',style:const TextStyle(fontSize:23,fontWeight:FontWeight.w800)),
        Text(data['payment_status']=='seller_reported_collected'?'Seller reports COD collected':data['payment_status']=='not_due'?'No payment due':'Cash due on delivery'),
        const SizedBox(height:22),const Text('Delivery details',style:TextStyle(fontWeight:FontWeight.w800,fontSize:19)),
        for(final key in ['full_name','phone','address','city','postal_code','country'])Text(data['delivery'][key] as String),
        const SizedBox(height:15),if((data['tracking'] as Map).values.any((v)=>v.toString().isNotEmpty))Text('Dispatch reference: ${data['tracking']['carrier']} · ${data['tracking']['reference']}'),
        if(actions.contains('dispatch'))...[
          TextField(controller:_carrier,maxLength:80,decoration:const InputDecoration(labelText:'Courier / carrier (optional)')),
          TextField(controller:_tracking,maxLength:100,decoration:const InputDecoration(labelText:'Tracking reference (optional)')),
        ],
        if(actions.contains('deliver'))CheckboxListTile(value:_collected,onChanged:_busy?null:(v)=>setState(()=>_collected=v??false),title:const Text('I confirm delivery and COD collection.')),
        Wrap(spacing:10,children:[for(final action in actions)OutlinedButton(style:OutlinedButton.styleFrom(foregroundColor:const Color(0xFF0C0D0E)),onPressed:_busy?null:()=>_act(action as String),child:Text({'confirm':'Confirm order','reject':'Decline order','cancel':'Cancel order','dispatch':'Mark dispatched','deliver':'Mark delivered & COD collected'}[action]??action.toString()))]),
        const SizedBox(height:22),const Text('Order history',style:TextStyle(fontWeight:FontWeight.w800)),for(final event in data['events'])Text('${_status(event['status'] as String)} · ${event['actor_role']} · ${event['created_at']}'),
      ],
    ]))));
  }
}
