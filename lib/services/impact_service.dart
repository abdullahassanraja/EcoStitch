import 'auth_service.dart';
import 'dart:typed_data';
import 'dart:convert';
import 'package:http/http.dart' as http;
import '../config/api_config.dart';

class ImpactService {
  static Future<Map<String,dynamic>> request(String path, {String method='GET', Map<String,dynamic>? body}) async {
    final request=http.Request(method,Uri.parse('${ApiConfig.baseUrl}$path'));
    if(body!=null){request.headers['Content-Type']='application/json';request.body=jsonEncode(body);}
    final response=await AuthService.client.send(request).then(http.Response.fromStream).timeout(const Duration(seconds:25));
    final data=jsonDecode(response.body) as Map<String,dynamic>;
    if(response.statusCode>=400)throw Exception(data['detail']?.toString()??'Request failed. Please retry.');
    return data;
  }
  static Future<Uint8List> productPdf(String id,String paper) async {
    final response=await AuthService.client.get(Uri.parse('${ApiConfig.baseUrl}/local/garments/$id/product-pattern.pdf?paper=$paper')).timeout(const Duration(seconds:30));
    if(response.statusCode!=200){
      final data=jsonDecode(response.body) as Map<String,dynamic>;
      throw Exception(data['detail']?.toString()??'Could not export product panels');
    }
    return response.bodyBytes;
  }
  static Future<Map<String,dynamic>> summary()=>request('/local/green-meter');
  static Future<Map<String,dynamic>> ideas(String id,double reserve)=>request('/local/garments/$id/recommendations?loss_percent=$reserve');
  static Future<Map<String,dynamic>> select(String id,String product,double reserve)=>request('/local/garments/$id/selection',method:'POST',body:{'product_id':product,'loss_percent':reserve});
  static Future<Map<String,dynamic>> complete(String id,double? weight)=>request('/local/garments/$id/completion',method:'PUT',body:{'weight_kg':weight});
  static Future<Map<String,dynamic>> undo(String id)=>request('/local/garments/$id/completion',method:'DELETE');
}
