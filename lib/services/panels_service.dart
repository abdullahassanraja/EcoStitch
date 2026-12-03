import 'auth_service.dart';
import 'dart:convert';
import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;
import '../config/api_config.dart';
import '../models/panel_item.dart';

enum MockupStatus {
  ready,
  unavailable,
  loading,
}

class MockupResponse {
  final MockupStatus status;
  final String? mockupUrl;
  final String? overlayUrl;
  final bool cached;
  final String? message;
  final Map<String,double> photoCuts;
  final List<Map<String,dynamic>> visibleRegions;

  const MockupResponse({
    required this.status,
    this.mockupUrl,
    this.overlayUrl,
    this.cached = false,
    this.message,
    this.photoCuts = const {},
    this.visibleRegions = const [],
  });

  factory MockupResponse.fromJson(Map<String, dynamic> json) {
    final statusStr = json['status']?.toString().toLowerCase() ?? 'unavailable';
    return MockupResponse(
      status: statusStr == 'ready' ? MockupStatus.ready : MockupStatus.unavailable,
      mockupUrl: (json['mockup_url'] ?? json['mockup_data_url']) == null ? null : Uri.parse('${ApiConfig.baseUrl}/').resolve((json['mockup_url'] ?? json['mockup_data_url']).toString()).toString(),
      overlayUrl: json['overlay_url']?.toString(),
      cached: json['cached'] == true,
      message: json['message']?.toString(),
      photoCuts: ((json['photo_cuts'] as Map?) ?? {}).map((key,value)=>MapEntry(key.toString(),(value as num).toDouble())),
      visibleRegions: ((json['visible_regions'] as List?) ?? []).map((row)=>Map<String,dynamic>.from(row)).toList(),
    );
  }
}

class PanelsResult {
  final String garmentId;
  final String garmentType;
  final String sizeLabel;
  final List<PanelItem> panels;

  const PanelsResult({
    required this.garmentId,
    required this.garmentType,
    required this.sizeLabel,
    required this.panels,
  });
}

class PanelsService {
  PanelsService._();
  static final PanelsService instance = PanelsService._();

  /// Calls POST /generate-panels to decompose garment into cutting panels.
  Future<PanelsResult> generatePanels({
    required String garmentId,
    String? garmentType,
    String? sizeLabel,
  }) async {
    final url = Uri.parse('${ApiConfig.baseUrl}/generate-panels');

    if (kDebugMode) {
      print('[PanelsService] Calling POST $url for garment $garmentId');
    }

    try {
      final response = await http
          .post(
            url,
            headers: {'Content-Type': 'application/json'},
            body: jsonEncode({
              'garment_id': garmentId,
              if (garmentType != null) 'garment_type': garmentType,
              if (sizeLabel != null) 'size_label': sizeLabel,
            }),
          )
          .timeout(const Duration(seconds: 15));

      if (response.statusCode == 200) {
        final Map<String, dynamic> data = jsonDecode(response.body);
        final rawPanels = (data['computed_panels'] as List?) ?? [];
        final panels = rawPanels
            .map((p) => PanelItem.fromJson(p as Map<String, dynamic>))
            .toList();

        if (panels.isEmpty) throw Exception('No panel geometry returned');

        return PanelsResult(
          garmentId: data['garment_id']?.toString() ?? garmentId,
          garmentType: data['garment_type']?.toString() ?? (garmentType ?? 't_shirt'),
          sizeLabel: data['size_label']?.toString() ?? (sizeLabel ?? 'M'),
          panels: panels,
        );
      } else {
        throw Exception('Server error: ${response.statusCode}');
      }
    } catch (e) {
      if (kDebugMode) {
        print('[PanelsService] Panel request failed: $e');
      }
      throw Exception('Panel generation failed. Check your connection and try again.');
    }
  }

  /// Calls POST /generate-ai-mockup to generate or retrieve AI mockup.
  /// Always returns HTTP 200 with {status: "ready"} or {status: "unavailable"}.
  Future<MockupResponse> generateAIMockup(String garmentId, {Map<String,double>? photoCuts}) async {
    final url = Uri.parse('${ApiConfig.baseUrl}/generate-ai-mockup');

    if (kDebugMode) {
      print('[PanelsService] Calling POST $url for AI mockup of $garmentId');
    }

    try {
      final response = await http
          .post(
            url,
            headers: {'Content-Type': 'application/json'},
            body: jsonEncode({'garment_id': garmentId, if(photoCuts!=null)'photo_cuts':photoCuts}),
          )
          .timeout(const Duration(seconds: 40));

      if (response.statusCode == 200) {
        final Map<String, dynamic> data = jsonDecode(response.body);
        return MockupResponse.fromJson(data);
      } else {
        return const MockupResponse(
          status: MockupStatus.unavailable,
          message: 'Server returned unavailable status',
        );
      }
    } catch (e) {
      if (kDebugMode) {
        print('[PanelsService] generateAIMockup request failed: $e');
      }
      return MockupResponse(
        status: MockupStatus.unavailable,
        message: 'AI mockup is currently unavailable ($e)',
      );
    }
  }

}
