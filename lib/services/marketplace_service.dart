import 'auth_service.dart';

class MarketplaceService {
  static Future<Map<String,dynamic>> request(String path,{String? method,Map<String,dynamic>? body})=>AuthService.request('/marketplace$path',method:method,body:body);
}
