import '../services/auth_service.dart';
import 'dart:math' as math;
import 'package:flutter/material.dart';
import '../services/impact_service.dart';
import 'package:printing/printing.dart';

class RecommendationsScreen extends StatefulWidget {
  final String garmentId;
  const RecommendationsScreen({super.key,required this.garmentId});
  @override
  State<RecommendationsScreen> createState()=>_RecommendationsScreenState();
}

class _RecommendationsScreenState extends State<RecommendationsScreen> {
  Map<String,dynamic>? _data;
  double _reserve=10;
  String _paper='A4';
  bool _busy=true;
  String? _error;
  @override
  void initState(){super.initState();_reserve=(AuthService.instance.user?['preferences']?['fabric_reserve'] as num?)?.toDouble()??10;_load(initial:true);}

  Future<void> _load({bool initial=false}) async {
    setState((){_busy=true;_error=null;});
    try{
      var data=await ImpactService.ideas(widget.garmentId,_reserve);
      if(initial&&data['selected_product']!=null){_reserve=(data['selected_product']['loss_percent'] as num).toDouble();data=await ImpactService.ideas(widget.garmentId,_reserve);}
      if(mounted)setState(()=>_data=data);
    }catch(error){if(mounted)setState(()=>_error=error.toString());}
    finally{if(mounted)setState(()=>_busy=false);}
  }

  Future<void> _select(Map<String,dynamic> product) async {
    setState(()=>_busy=true);
    try{await ImpactService.select(widget.garmentId,product['id'] as String,_reserve);if(mounted)await _load();}
    catch(error){if(mounted)setState(()=>_error=error.toString());}
    finally{if(mounted)setState(()=>_busy=false);}
  }

  Future<void> _export() async {
    setState(()=>_busy=true);
    try {
      final bytes=await ImpactService.productPdf(widget.garmentId,_paper);
      await Printing.sharePdf(bytes:bytes,filename:'ecostitch-product-$_paper.pdf');
    } catch(error) {if(mounted)setState(()=>_error=error.toString());}
    finally {if(mounted)setState(()=>_busy=false);}
  }

  Future<void> _complete() async {
    final controller=TextEditingController();
    String? error;
    final result=await showDialog<Map<String,dynamic>>(context:context,builder:(context)=>StatefulBuilder(builder:(context,update)=>AlertDialog(
      title:const Text('Completed your upcycle?'),
      content:Column(mainAxisSize:MainAxisSize.min,children:[
        const Text('Confirm you have finished making this product. Leave weight blank to use a project estimate, or enter your garment’s weighed value.'),
        const SizedBox(height:16),
        TextField(controller:controller,keyboardType:const TextInputType.numberWithOptions(decimal:true),decoration:InputDecoration(labelText:'Garment weight (kg)',errorText:error)),
      ]),
      actions:[TextButton(onPressed:()=>Navigator.pop(context),child:const Text('Cancel')),FilledButton(onPressed:(){
        final text=controller.text.trim();final weight=text.isEmpty?null:double.tryParse(text);
        if(text.isNotEmpty&&(weight==null||!weight.isFinite||weight<=0||weight>20)){update(()=>error='Enter a weight above 0 and at most 20 kg');return;}
        Navigator.pop(context,{'weight_kg':weight});
      },child:const Text('Confirm completed'))],
    )));
    controller.dispose();if(result==null||!mounted)return;
    setState(()=>_busy=true);
    try{await ImpactService.complete(widget.garmentId,result['weight_kg'] as double?);if(mounted)await _load();}
    catch(error){if(mounted)setState(()=>_error=error.toString());}
    finally{if(mounted)setState(()=>_busy=false);}
  }

  @override
  Widget build(BuildContext context){
    final candidates=(_data?['candidates'] as List?)??[];
    final selected=_data?['selected_product'] as Map<String,dynamic>?;
    final completed=_data?['completed']==true;
    final matches=candidates.where((p)=>p['id']==selected?['id']).toList();
    final active=selected!=null&&(selected['loss_percent'] as num).toDouble()==_reserve&&matches.isNotEmpty?Map<String,dynamic>.from(matches.first):null;
    return Scaffold(backgroundColor:Colors.white,appBar:AppBar(title:const Text('Upcycling ideas'),backgroundColor:Colors.white),body:Center(child:ConstrainedBox(constraints:const BoxConstraints(maxWidth:960),child:ListView(padding:const EdgeInsets.all(20),children:[
      const Text('What will you make?',style:TextStyle(fontSize:29,fontWeight:FontWeight.w800,letterSpacing:-1)),
      const SizedBox(height:8),const Text('Ideas that fit your estimated template panels.',style:TextStyle(color:Color(0xFF697386))),
      const SizedBox(height:18),
      if(_data!=null)Container(padding:const EdgeInsets.all(16),decoration:BoxDecoration(color:const Color(0xFFEFF9DC),borderRadius:BorderRadius.circular(16)),child:Text('${(_data!['available_area_cm2'] as num).toStringAsFixed(0)} cm² available after ${_reserve.toInt()}% reserve',style:const TextStyle(fontSize:18,fontWeight:FontWeight.w700))),
      Row(children:[const Expanded(child:Text('Fabric reserve')),DropdownButton<double>(value:_reserve,items:({...<double>{0,10,15,20,30,50},_reserve}.toList()..sort()).map((n)=>DropdownMenuItem(value:n,child:Text('$n%'))).toList(),onChanged:_busy?null:(value){if(value!=null){_reserve=value;_load();}})]),
      const Text('Prototype cut dimensions include 1 cm seam allowance. Actual fabric, grain and damage still need checking.',style:TextStyle(fontSize:12,color:Color(0xFF697386),height:1.5)),
      if(_busy)const Padding(padding:EdgeInsets.all(20),child:Center(child:CircularProgressIndicator())),
      if(_error!=null)...[Text(_error!,style:const TextStyle(color:Colors.red)),TextButton(onPressed:_busy?null:()=>_load(),child:const Text('Retry'))],
      if(active!=null)...[
        const SizedBox(height:20),Text('Your project: ${active['name']}',style:const TextStyle(fontSize:21,fontWeight:FontWeight.w800)),
        const SizedBox(height:12),
        AspectRatio(aspectRatio:640/(math.max(1,((active['layout'] as List).length/2).ceil())*220),child:CustomPaint(painter:_FitPainter(active['layout'] as List))),
        const Text('Template fit checked; verify against your garment.',style:TextStyle(fontSize:11,color:Color(0xFF697386))),
        const SizedBox(height:18),
        const Text('Product cutting panels',style:TextStyle(fontSize:19,fontWeight:FontWeight.w800)),
        const Text('Solid: cut line. Dashed: 1 cm seam allowance. Preview is scaled.',style:TextStyle(fontSize:12)),
        ...(active['pieces'] as List).asMap().entries.map((entry){final p=entry.value;return Padding(
          padding:const EdgeInsets.symmetric(vertical:10),child:Column(crossAxisAlignment:CrossAxisAlignment.start,children:[
            Text('P${entry.key+1} - ${p['name']} | Cut ${p['quantity']}',style:const TextStyle(fontWeight:FontWeight.w700)),
            SizedBox(height:170,width:double.infinity,child:CustomPaint(painter:_ProductPanelPainter(Map<String,dynamic>.from(p)))),
            Text('Cut ${p['width_cm']} x ${p['height_cm']} cm | Finished ${p['finished_width_cm']} x ${p['finished_height_cm']} cm',style:const TextStyle(fontSize:12)),
          ]));}),
        Text(active['fit_explanation']?.toString()??'All cut pieces fit the estimated source panels.'),
        Row(children:[const Expanded(child:Text('Print paper')),DropdownButton<String>(value:_paper,items:const [DropdownMenuItem(value:'A4',child:Text('A4')),DropdownMenuItem(value:'Letter',child:Text('Letter'))],onChanged:_busy?null:(value){if(value!=null)setState(()=>_paper=value);})]),
        OutlinedButton.icon(onPressed:_busy?null:_export,icon:const Icon(Icons.picture_as_pdf_outlined),label:const Text('Download product panels PDF')),
        const Text('Includes full-size tiled masters. Print at 100% and check the 5 cm square. Stitching instructions are optional and on hold.',style:TextStyle(fontSize:12,color:Color(0xFF697386))),
        const Text('Tools: matching thread, needle or sewing machine, scissors and ruler.',style:TextStyle(fontSize:12)),
        if((active['extras'] as List).isNotEmpty)Text('Also needed: ${(active['extras'] as List).join(', ')}'),
        const SizedBox(height:12),
        FilledButton(onPressed:_busy||completed?null:_complete,style:FilledButton.styleFrom(backgroundColor:const Color(0xFF123E2D)),child:Text(completed?'Recorded in your Green Meter':'I’ve completed this upcycle')),
        if(completed)TextButton(onPressed:_busy?null:()async{await ImpactService.undo(widget.garmentId);if(mounted)await _load();},child:const Text('Undo completion')),
      ],
      const SizedBox(height:20),
      for(final item in candidates)Card(color:active?['id']==item['id']?const Color(0xFFF3FFD9):const Color(0xFFF7F8F5),elevation:0,margin:const EdgeInsets.only(bottom:12),child:Padding(padding:const EdgeInsets.all(16),child:Column(crossAxisAlignment:CrossAxisAlignment.start,children:[
        Text(item['category'] as String,style:const TextStyle(fontSize:11,color:Color(0xFF697386))),
        Text(item['name'] as String,style:const TextStyle(fontSize:21,fontWeight:FontWeight.w800)),
        const SizedBox(height:8),Text(item['description'] as String),
        const SizedBox(height:10),Text('${item['required_area_cm2']} cm² needed • ${item['utilization_percent']}% use'),
        Text(item['fit_explanation']?.toString()??'',style:const TextStyle(fontSize:12)),
        const Text('✓ Template fit checked',style:TextStyle(color:Color(0xFF496526),fontSize:12)),
        const SizedBox(height:10),OutlinedButton(onPressed:_busy||completed?null:()=>_select(Map<String,dynamic>.from(item)),child:Text(active?['id']==item['id']?'Selected ✓':'Choose ${item['name']}')),
      ]))),
      if(_data!=null&&(_data!['excluded'] as List).isNotEmpty)ExpansionTile(title:const Text('Why other products were excluded'),children:[for(final p in _data!['excluded'])ListTile(title:Text(p['name'] as String),subtitle:Text(p['reason']=='insufficient_area'?'Not enough fabric after reserve.':p['reason']=='garment_compatibility'?'Not recommended for this garment category.':'The layout search could not fit every cut piece.'))]),
      if(_data!=null&&candidates.isEmpty&&!_busy)const Text('No template passed both checks. Try a different garment or reserve.'),
    ]))));
  }
}

class _FitPainter extends CustomPainter {
  final List stocks;
  _FitPainter(this.stocks);
  @override
  void paint(Canvas canvas,Size size){
    canvas.scale(size.width/640);final paint=Paint();
    canvas.drawRect(Rect.fromLTWH(0,0,640,math.max(1,(stocks.length/2).ceil()).toDouble()*220),paint..color=const Color(0xFFF1F3F0));
    for(var i=0;i<stocks.length;i++){
      final stock=stocks[i];final w=(stock['width_cm'] as num).toDouble(),h=(stock['height_cm'] as num).toDouble();
      final scale=math.min(270/w,165/h);final x=(i%2).toDouble()*320+22+(270-w*scale)/2, y=(i~/2).toDouble()*220+35;
      final path=Path();final outline=stock['outline'] as List;
      for(var j=0;j<outline.length;j++){final point=outline[j];if(j==0){path.moveTo(x+(point[0] as num)*w*scale,y+(point[1] as num)*h*scale);}else{path.lineTo(x+(point[0] as num)*w*scale,y+(point[1] as num)*h*scale);}}
      path.close();canvas.drawPath(path,paint..color=const Color(0xFFD9E2E8));
      for(final p in stock['placements']){canvas.drawRect(Rect.fromLTWH(x+(p['x_cm'] as num)*scale,y+(p['y_cm'] as num)*scale,(p['width_cm'] as num).toDouble()*scale,(p['height_cm'] as num).toDouble()*scale),paint..color=const Color(0xFFCCFF00));}
    }
  }
  @override
  bool shouldRepaint(covariant _FitPainter oldDelegate)=>stocks!=oldDelegate.stocks;
}


class _ProductPanelPainter extends CustomPainter {
  final Map<String,dynamic> piece;
  _ProductPanelPainter(this.piece);
  @override
  void paint(Canvas canvas,Size size){
    final w=(piece['width_cm'] as num).toDouble(),h=(piece['height_cm'] as num).toDouble();
    final scale=math.min((size.width-40)/w,140/h);
    final x=(size.width-w*scale)/2,y=(size.height-h*scale)/2;
    final rect=Rect.fromLTWH(x,y,w*scale,h*scale);
    canvas.drawRect(rect,Paint()..color=const Color(0xFFE7F3D4));
    final paint=Paint()..color=const Color(0xFF244A31)..style=PaintingStyle.stroke..strokeWidth=1.5;
    canvas.drawRect(rect,paint);
    final seam=rect.deflate((piece['seam_allowance_cm'] as num)*scale);
    final path=Path()..addRect(seam);
    for(final metric in path.computeMetrics()){
      for(double d=0;d<metric.length;d+=9){canvas.drawPath(metric.extractPath(d,math.min(d+5,metric.length)),paint..strokeWidth=1);}
    }
  }
  @override
  bool shouldRepaint(covariant _ProductPanelPainter oldDelegate)=>piece!=oldDelegate.piece;
}
