import 'package:flutter/material.dart';

class BrandLogo extends StatelessWidget {
  final double width;
  const BrandLogo({super.key,this.width=130});
  @override
  Widget build(BuildContext context)=>Semantics(label:'EcoStitch',image:true,child:Image.asset('assets/images/ecostitch_logo_neon.png',width:width,fit:BoxFit.contain));
}
