import 'dart:io' show Platform;
import 'package:flutter/foundation.dart';

/// Configurable API base URL for EcoStitch backend services.
/// Supports compile-time configuration via `--dart-define=API_BASE_URL=...`,
/// runtime overrides via [setBaseUrl], and platform-aware defaults.
class ApiConfig {
  ApiConfig._();

  static const String _defaultDevUrl = 'http://localhost:8000';
  static const String _androidEmulatorUrl = 'http://10.0.2.2:8000';

  static String? _overrideBaseUrl;

  /// Returns the active API base URL.
  static String get baseUrl {
    if (_overrideBaseUrl != null && _overrideBaseUrl!.isNotEmpty) {
      return _overrideBaseUrl!;
    }

    const compileTimeDefined = String.fromEnvironment('API_BASE_URL');
    if (compileTimeDefined.isNotEmpty) {
      return compileTimeDefined;
    }

    if (kIsWeb) {
      return _defaultDevUrl;
    }

    try {
      if (Platform.isAndroid) {
        return _androidEmulatorUrl;
      }
    } catch (_) {}

    return _defaultDevUrl;
  }

  /// Allows dynamically overriding the API base URL at runtime.
  static void setBaseUrl(String url) {
    _overrideBaseUrl = url.trim().replaceAll(RegExp(r'/+$'), '');
  }

  /// Resets to default calculated URL.
  static void resetBaseUrl() {
    _overrideBaseUrl = null;
  }
}
