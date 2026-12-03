import 'auth_service.dart';
import 'dart:convert';
import 'package:http/http.dart' as http;
import 'package:image_picker/image_picker.dart';
import '../config/api_config.dart';

class GarmentUploadResult {
  final String garmentId;
  final String storagePath;
  final String userId;

  const GarmentUploadResult({
    required this.garmentId,
    required this.storagePath,
    required this.userId,
  });
}

/// Uploads to the local API, which stores images and garments in SQLite/files.
class GarmentUploadService {
  GarmentUploadService._();
  static final GarmentUploadService instance = GarmentUploadService._();

  Future<String> ensureAuthenticatedUserId() async => AuthService.instance.user?['id'] as String? ?? (throw Exception('Sign in to continue'));

  Future<GarmentUploadResult> uploadGarmentImage(XFile imageFile, {String? garmentType, String? sizeLabel}) async {
    final bytes = await imageFile.readAsBytes();
    if (bytes.isEmpty) throw Exception('Selected image is empty');
    final response = await AuthService.client.post(Uri.parse('${ApiConfig.baseUrl}/local/garments'),
      headers: {'Content-Type':'application/json'},
      body: jsonEncode({'image_data':base64Encode(bytes), 'garment_type':garmentType ?? 't_shirt', 'size_label':sizeLabel ?? 'M'}),
    ).timeout(const Duration(seconds: 30));
    if (response.statusCode != 201) throw Exception('Local upload failed (${response.statusCode}). Please retry.');
    final data = jsonDecode(response.body) as Map<String,dynamic>;
    return GarmentUploadResult(garmentId:data['id'] as String, storagePath:data['storage_path'] as String, userId:data['user_id'] as String);
  }
}
