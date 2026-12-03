/// Supabase Configuration for EcoStitch
///
/// Contains the Supabase project URL, anonymous public key,
/// and storage bucket constants.
class SupabaseConfig {
  /// Supabase Project URL
  /// Replace with your own project URL if needed.
  static const String supabaseUrl = '';

  /// Supabase Anonymous Public API Key (anon key)
  /// Replace with your own anon key if needed.
  static const String supabaseAnonKey =
      '';

  /// Storage bucket for raw and uploaded garment images
  static const String garmentImagesBucket = 'garment-images';

  /// Database table for garments
  static const String garmentsTable = 'garments';
}
