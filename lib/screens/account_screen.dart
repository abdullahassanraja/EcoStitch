import 'package:flutter/material.dart';
import '../services/auth_service.dart';

class AccountScreen extends StatefulWidget {
  final bool onboarding;
  const AccountScreen({super.key,this.onboarding=false});
  @override
  State<AccountScreen> createState()=>_AccountScreenState();
}
class _AccountScreenState extends State<AccountScreen> {
  late final TextEditingController _name;
  final _current=TextEditingController(),_password=TextEditingController(),_confirm=TextEditingController();
  late String _units;late int _reserve;bool _busy=false;String? _message;
  @override
  void initState(){super.initState();final u=AuthService.instance.user!;_name=TextEditingController(text:u['name'] as String);_units=u['preferences']?['units'] as String? ?? 'cm';_reserve=(u['preferences']?['fabric_reserve'] as num?)?.toInt()??10;}
  @override
  void dispose(){_name.dispose();_current.dispose();_password.dispose();_confirm.dispose();super.dispose();}
  Future<void> _run(Future<void> Function() action,String success) async {
    setState((){_busy=true;_message=null;});
    try{await action();if(mounted)setState(()=>_message=success);}catch(e){if(mounted)setState(()=>_message=e.toString());}
    finally{if(mounted)setState(()=>_busy=false);}
  }
  @override
  Widget build(BuildContext context){
    final user=AuthService.instance.user!;
    return Scaffold(backgroundColor:const Color(0xFFF7F6EF),appBar:AppBar(title:Text(widget.onboarding?'One last introduction':'Profile & settings'),automaticallyImplyLeading:!widget.onboarding),body:Center(child:ConstrainedBox(constraints:const BoxConstraints(maxWidth:540),child:ListView(padding:const EdgeInsets.all(24),children:[
      Text(widget.onboarding?'What should we call you?':'Your little corner.',style:const TextStyle(fontSize:29,fontWeight:FontWeight.w800,color:Color(0xFF193E30))),
      const SizedBox(height:12),Text(widget.onboarding?'Google confirmed your identity. Confirm your full name before opening your workspace.':user['email'] as String),
      TextField(controller:_name,autofillHints:const [AutofillHints.name],maxLength:80,decoration:const InputDecoration(labelText:'Full name')),
      if(!widget.onboarding)...[
        Row(children:[const Expanded(child:Text('Measurement units')),DropdownButton<String>(value:_units,items:const [DropdownMenuItem(value:'cm',child:Text('Centimetres')),DropdownMenuItem(value:'in',child:Text('Inches'))],onChanged:_busy?null:(v){if(v!=null)setState(()=>_units=v);})]),
        Row(children:[const Expanded(child:Text('Default fabric reserve')),DropdownButton<int>(value:_reserve,items:[for(final n in [0,10,15,20,30,50])DropdownMenuItem(value:n,child:Text('$n%'))],onChanged:_busy?null:(v){if(v!=null)setState(()=>_reserve=v);})]),
      ],
      const SizedBox(height:16),FilledButton(onPressed:_busy?null:()=>_run(()=>AuthService.instance.updateProfile(_name.text.trim(),_units,_reserve),'Profile saved.'),child:Text(widget.onboarding?'Open my workspace':'Save preferences')),
      if(!widget.onboarding)...[
        const SizedBox(height:20),Text(user['email_verified']==true?'Email verified':'Email not verified yet'),
        if(user['email_verified']!=true)OutlinedButton(onPressed:_busy?null:()=>_run(()async{await AuthService.request('/auth/send-verification',body:{});},'Verification link sent. Check your inbox.'),child:const Text('Send verification email')),
        TextButton(onPressed:_busy?null:()=>_run(AuthService.instance.refresh,'Account status refreshed.'),child:const Text('Refresh verification status')),
        if(user['has_password']==true)...[
          const SizedBox(height:20),const Text('Change password',style:TextStyle(fontSize:20,fontWeight:FontWeight.w700)),
          TextField(controller:_current,obscureText:true,autofillHints:const [AutofillHints.password],decoration:const InputDecoration(labelText:'Current password')),
          TextField(controller:_password,obscureText:true,autofillHints:const [AutofillHints.newPassword],decoration:const InputDecoration(labelText:'New password',helperText:'At least 10 characters')),
          TextField(controller:_confirm,obscureText:true,decoration:const InputDecoration(labelText:'Confirm new password')),
          OutlinedButton(onPressed:_busy?null:()=>_run(()async{
            if(_password.text!=_confirm.text)throw Exception('New passwords do not match');
            await AuthService.instance.changePassword(_current.text,_password.text);_current.clear();_password.clear();_confirm.clear();
          },'Password updated. Other sessions signed out.'),child:const Text('Update password')),
        ]else const Text('You sign in with Google. Manage your password in your Google Account.'),
      ],
      if(_message!=null)Padding(padding:const EdgeInsets.symmetric(vertical:14),child:Text(_message!)),
      if(_busy)const LinearProgressIndicator(),
      TextButton(onPressed:_busy?null:AuthService.instance.signOut,child:Text(widget.onboarding?'Use a different account':'Sign out')),
    ]))));
  }
}
