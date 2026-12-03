import 'package:flutter/material.dart';
import '../services/auth_service.dart';

class AuthScreen extends StatefulWidget {
  const AuthScreen({super.key});
  @override
  State<AuthScreen> createState()=>_AuthScreenState();
}
class _AuthScreenState extends State<AuthScreen> {
  final _email=TextEditingController(),_password=TextEditingController(),_name=TextEditingController();
  bool _register=false,_busy=false;String? _error;
  @override
  void dispose(){_email.dispose();_password.dispose();_name.dispose();super.dispose();}
  Future<void> _run(Future<void> Function() action) async {
    setState((){_busy=true;_error=null;});
    try{await action();}catch(e){if(mounted)setState(()=>_error=e.toString());}
    finally{if(mounted)setState(()=>_busy=false);}
  }
  Future<void> _forgot() async {
    await _run(()async{
      final result=await AuthService.request('/auth/forgot-password',body:{'email':_email.text.trim()});
      if(mounted)ScaffoldMessenger.of(context).showSnackBar(SnackBar(content:Text(result['message'] as String)));
    });
  }
  @override
  Widget build(BuildContext context)=>Scaffold(backgroundColor:const Color(0xFFF7F6EF),body:SafeArea(child:Center(child:ConstrainedBox(constraints:const BoxConstraints(maxWidth:460),child:SingleChildScrollView(padding:const EdgeInsets.all(28),child:Column(crossAxisAlignment:CrossAxisAlignment.start,children:[
    const Text('Ec✳Stitch',style:TextStyle(fontSize:27,color:Color(0xFF193E30))),
    const SizedBox(height:32),const Text('Your clothes.\nA second chance.',style:TextStyle(fontSize:43,height:1.05,fontWeight:FontWeight.w800,color:Color(0xFF193E30))),
    const SizedBox(height:18),const Text('Turn the clothes you love into something you’ll love again. Sign in for your own projects and Green Meter.'),
    const SizedBox(height:28),Text(_register?'A fresh beginning.':'Welcome back.',style:const TextStyle(fontSize:25,fontWeight:FontWeight.w700)),
    const SizedBox(height:16),OutlinedButton(onPressed:_busy?null:()=>_run(AuthService.instance.googleSignIn),child:const Text('Continue with Google')),
    if(_register)TextField(controller:_name,autofillHints:const [AutofillHints.name],decoration:const InputDecoration(labelText:'Your name')),
    TextField(controller:_email,keyboardType:TextInputType.emailAddress,autofillHints:const [AutofillHints.username],decoration:const InputDecoration(labelText:'Email address')),
    TextField(controller:_password,obscureText:true,autofillHints:[_register?AutofillHints.newPassword:AutofillHints.password],decoration:InputDecoration(labelText:'Password',helperText:_register?'At least 10 characters':null)),
    if(_error!=null)Padding(padding:const EdgeInsets.symmetric(vertical:12),child:Text(_error!,style:const TextStyle(color:Colors.red))),
    const SizedBox(height:22),SizedBox(width:double.infinity,child:FilledButton(onPressed:_busy?null:()=>_run(()=>AuthService.instance.emailSignIn(_email.text.trim(),_password.text,name:_register?_name.text:null)),style:FilledButton.styleFrom(backgroundColor:const Color(0xFF193E30),padding:const EdgeInsets.all(16)),child:Text(_busy?'Please wait…':_register?'Create my account':'Sign in'))),
    if(!_register)TextButton(onPressed:_busy?null:_forgot,child:const Text('Forgot password? Enter your email above, then tap here.')),
    TextButton(onPressed:_busy?null:()=>setState(()=>_register=!_register),child:Text(_register?'Already have an account? Sign in':'New here? Create an account')),
  ]))))));
}
