import 'auth_service.dart';
import 'dart:convert';
import 'package:http/http.dart' as http;
import '../config/api_config.dart';

/// Reads locally stored template size charts; measurements are estimates.
class SizeStandardsService {
  SizeStandardsService._();
  static final SizeStandardsService instance = SizeStandardsService._();

  Future<List<String>> fetchSizeLabels(String garmentType) async {
    final rows = await fetchSizeChart(garmentType);
    return rows.map((row) => row['size_label'] as String).toList();
  }

  Future<List<Map<String,dynamic>>> fetchSizeChart(String garmentType) async {
    final response = await AuthService.client.get(Uri.parse('${ApiConfig.baseUrl}/local/sizes/$garmentType')).timeout(const Duration(seconds: 15));
    if (response.statusCode != 200) throw Exception('Could not load the local size chart. Please retry.');
    return (jsonDecode(response.body) as List).map((row) => Map<String,dynamic>.from(row)).toList();
  }
}
