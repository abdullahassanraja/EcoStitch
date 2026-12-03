import 'dart:convert';
import 'package:flutter/foundation.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:google_sign_in/google_sign_in.dart';
import 'package:http/http.dart' as http;
import '../config/api_config.dart';

class AuthService extends ChangeNotifier {
  AuthService._();
  static final instance=AuthService._();
  static final client=_SessionClient();
  static const _storage=FlutterSecureStorage();
  String? _token;
  Map<String,dynamic>? user;
  bool get signedIn=>user!=null&&_token!=null;
  static Map<String,String> get headers=>instance._token==null?{}:{'Authorization':'Bearer ${instance._token}'};

  Future<void> initialize() async {
    _token=await _storage.read(key:'ecostitch_session');
    if(_token==null)return;
    try {final result=await request('/auth/me');user=Map<String,dynamic>.from(result['user']);}
    catch(_){_token=null;await _storage.delete(key:'ecostitch_session');}
  }
  static Future<Map<String,dynamic>> request(String path,{Map<String,dynamic>? body,String? method}) async {
    final req=http.Request(method??(body==null?'GET':'POST'),Uri.parse('${ApiConfig.baseUrl}$path'));
    req.headers.addAll({'X-EcoStitch-Client':'native',...headers});
    if(body!=null){req.headers['Content-Type']='application/json';req.body=jsonEncode(body);}
    final response=await client.send(req).then(http.Response.fromStream).timeout(const Duration(seconds:25));
    final data=jsonDecode(response.body) as Map<String,dynamic>;
    if(response.statusCode>=400)throw Exception(data['detail']?.toString()??'Please try again');
    return data;
  }
  Future<void> _accept(Map<String,dynamic> data) async {
    _token=data['session_token'] as String;
    user=Map<String,dynamic>.from(data['user']);
    await _storage.write(key:'ecostitch_session',value:_token);notifyListeners();
  }
  Future<void> emailSignIn(String email,String password,{String? name}) async {
    await _accept(await request(name==null?'/auth/login':'/auth/register',body:{'email':email,'password':password,'name':name??''}));
  }
  Future<void> googleSignIn() async {
    final config=await request('/auth/config');
    if(config['google_enabled']!=true)throw Exception('Google sign-in is not configured');
    final google=GoogleSignIn(serverClientId:config['google_client_id'] as String,scopes:['email','profile']);
    final account=await google.signIn();if(account==null)return;
    final credentials=await account.authentication;
    if(credentials.idToken==null)throw Exception('Google did not return an identity token');
    await _accept(await request('/auth/google/token',body:{'id_token':credentials.idToken}));
  }
  Future<void> refresh() async {
    final data=await request('/auth/me');user=Map<String,dynamic>.from(data['user']);notifyListeners();
  }
  Future<void> updateProfile(String name,String units,int reserve) async {
    final data=await request('/auth/profile',method:'PUT',body:{'name':name,'preferences':{'units':units,'fabric_reserve':reserve}});
    user=Map<String,dynamic>.from(data['user']);notifyListeners();
  }
  Future<void> changePassword(String current,String password) async {
    final data=await request('/auth/change-password',body:{'current_password':current,'new_password':password});
    _token=data['session_token'] as String;await _storage.write(key:'ecostitch_session',value:_token);
  }
  Future<void> signOut() async {
    try {await request('/auth/logout',body:{});}
    finally {_token=null;user=null;await _storage.delete(key:'ecostitch_session');notifyListeners();}
  }
}

class _SessionClient extends http.BaseClient {
  final http.Client _inner=http.Client();
  @override
  Future<http.StreamedResponse> send(http.BaseRequest request) {
    final api=Uri.parse(ApiConfig.baseUrl);
    if(request.url.host==api.host&&request.url.port==api.port)request.headers.addAll(AuthService.headers);
    return _inner.send(request);
  }
}
