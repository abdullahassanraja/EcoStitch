import 'auth_service.dart';
import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;
import 'package:pdf/pdf.dart';
import 'package:pdf/widgets.dart' as pw;
import 'package:printing/printing.dart';
import '../models/panel_item.dart';

/// PDF Generation and Export service for EcoStitch garment panels.
/// Generates a 2-page document:
/// - Page 1: Static pattern diagram with dimensions, labels, and cutting table.
/// - Page 2: AI mockup of the uploaded photo split into panels (or fallback note).
class PdfExportService {
  PdfExportService._();
  static final PdfExportService instance = PdfExportService._();

  static const PdfColor greenDeep = PdfColor.fromInt(0xFF234430);
  static const PdfColor gold = PdfColor.fromInt(0xFFB98A3E);
  static const PdfColor cream = PdfColor.fromInt(0xFFF9F7F2);
  static const PdfColor mintTop = PdfColor.fromInt(0xFFEDF4EE);
  static const PdfColor ink = PdfColor.fromInt(0xFF1E2822);
  static const PdfColor inkSoft = PdfColor.fromInt(0xFF5D6B62);

  Future<void> exportPatternPdf({
    required String garmentId,
    required String garmentType,
    required String sizeLabel,
    required List<PanelItem> panels,
    String? mockupUrl,
    bool useInches = false,
    PdfPageFormat pageFormat = PdfPageFormat.a4,
  }) async {
    final pdf = pw.Document(
      title: 'EcoStitch Pattern - $garmentType ($sizeLabel)',
      author: 'EcoStitch Upcycling App',
    );

    // Fetch AI mockup image bytes if available
    Uint8List? mockupImageBytes;
    if (mockupUrl != null && mockupUrl.isNotEmpty) {
      try {
        final res = await AuthService.client.get(Uri.parse(mockupUrl)).timeout(const Duration(seconds: 12));
        if (res.statusCode == 200) {
          mockupImageBytes = res.bodyBytes;
        }
      } catch (e) {
        if (kDebugMode) {
          print('[PdfExportService] Failed to load mockup image for PDF: $e');
        }
      }
    }

    // -------------------------------------------------------------
    // PAGE 1: Static Diagram & Cutting Specifications Table
    // -------------------------------------------------------------
    pdf.addPage(
      pw.Page(
        pageFormat: pageFormat,
        margin: const pw.EdgeInsets.all(32),
        build: (pw.Context context) {
          return pw.Column(
            crossAxisAlignment: pw.CrossAxisAlignment.start,
            children: [
              // Header Banner
              _buildPdfHeader(garmentType, sizeLabel, garmentId),
              pw.SizedBox(height: 18),

              // Page Title & Instructions
              pw.Row(
                mainAxisAlignment: pw.MainAxisAlignment.spaceBetween,
                children: [
                  pw.Text(
                    'PAGE 1: DECONSTRUCTION PATTERN DIAGRAM',
                    style: pw.TextStyle(
                      color: greenDeep,
                      fontSize: 12,
                      fontWeight: pw.FontWeight.bold,
                      letterSpacing: 0.8,
                    ),
                  ),
                  pw.Text(
                    'Units: ${useInches ? "Inches (in)" : "Centimeters (cm)"}',
                    style: const pw.TextStyle(color: inkSoft, fontSize: 10),
                  ),
                ],
              ),
              pw.SizedBox(height: 12),

              // Visual Panel Cards Layout
              _buildPanelsVisualGrid(panels, useInches),
              pw.SizedBox(height: 20),

              // Cutting Specification Table
              pw.Text(
                'PATTERN CUTTING LIST',
                style: pw.TextStyle(
                  color: greenDeep,
                  fontSize: 11,
                  fontWeight: pw.FontWeight.bold,
                  letterSpacing: 0.5,
                ),
              ),
              pw.SizedBox(height: 8),
              _buildCuttingTable(panels, useInches),

              pw.Spacer(),

              // Sustainability Footer
              _buildPdfFooter(pageNumber: 1, totalPages: 2),
            ],
          );
        },
      ),
    );

    // -------------------------------------------------------------
    // PAGE 2: AI Mockup or Fallback Note
    // -------------------------------------------------------------
    pdf.addPage(
      pw.Page(
        pageFormat: pageFormat,
        margin: const pw.EdgeInsets.all(32),
        build: (pw.Context context) {
          return pw.Column(
            crossAxisAlignment: pw.CrossAxisAlignment.start,
            children: [
              // Header
              _buildPdfHeader(garmentType, sizeLabel, garmentId),
              pw.SizedBox(height: 18),

              pw.Text(
                'PAGE 2: AI GARMENT MOCKUP & PLACEMENT',
                style: pw.TextStyle(
                  color: greenDeep,
                  fontSize: 12,
                  fontWeight: pw.FontWeight.bold,
                  letterSpacing: 0.8,
                ),
              ),
              pw.SizedBox(height: 14),

              if (mockupImageBytes != null) ...[
                pw.Center(
                  child: pw.Container(
                    height: 380,
                    decoration: pw.BoxDecoration(
                      color: cream,
                      borderRadius: const pw.BorderRadius.all(pw.Radius.circular(12)),
                      border: pw.Border.all(color: gold, width: 1.5),
                    ),
                    padding: const pw.EdgeInsets.all(12),
                    child: pw.Image(
                      pw.MemoryImage(mockupImageBytes),
                      fit: pw.BoxFit.contain,
                    ),
                  ),
                ),
                pw.SizedBox(height: 12),
                pw.Center(
                  child: pw.Container(
                    padding: const pw.EdgeInsets.symmetric(horizontal: 14, vertical: 6),
                    decoration: const pw.BoxDecoration(
                      color: mintTop,
                      borderRadius: pw.BorderRadius.all(pw.Radius.circular(16)),
                    ),
                    child: pw.Text(
                      'Illustrative only, cut from the diagram on Page 1',
                      style: pw.TextStyle(
                        color: greenDeep,
                        fontSize: 10,
                        fontWeight: pw.FontWeight.bold,
                      ),
                    ),
                  ),
                ),
              ] else ...[
                // Mockup Unavailable Notice Card
                pw.Container(
                  padding: const pw.EdgeInsets.all(24),
                  decoration: pw.BoxDecoration(
                    color: mintTop,
                    borderRadius: const pw.BorderRadius.all(pw.Radius.circular(12)),
                    border: pw.Border.all(color: gold, width: 1.2),
                  ),
                  child: pw.Column(
                    crossAxisAlignment: pw.CrossAxisAlignment.start,
                    children: [
                      pw.Text(
                        'AI Mockup Notice',
                        style: pw.TextStyle(
                          color: greenDeep,
                          fontSize: 16,
                          fontWeight: pw.FontWeight.bold,
                        ),
                      ),
                      pw.SizedBox(height: 8),
                      pw.Text(
                        'The photographic AI mockup was unavailable during pattern generation. '
                        'Please use the exact measurements and shape templates provided on Page 1 '
                        'for all garment cutting and panel transformation operations.',
                        style: const pw.TextStyle(color: ink, fontSize: 11, lineSpacing: 2),
                      ),
                    ],
                  ),
                ),
                pw.SizedBox(height: 24),

                // Helpful Cutting Instructions
                pw.Container(
                  padding: const pw.EdgeInsets.all(18),
                  decoration: pw.BoxDecoration(
                    color: cream,
                    borderRadius: const pw.BorderRadius.all(pw.Radius.circular(10)),
                  ),
                  child: pw.Column(
                    crossAxisAlignment: pw.CrossAxisAlignment.start,
                    children: [
                      pw.Text(
                        'Upcycling & Cutting Guidelines:',
                        style: pw.TextStyle(
                          color: greenDeep,
                          fontSize: 12,
                          fontWeight: pw.FontWeight.bold,
                        ),
                      ),
                      pw.SizedBox(height: 8),
                      _buildBulletPoint('1. Press and iron garment flat on a clean cutting surface.'),
                      _buildBulletPoint('2. Align seams and pin garment layers securely before cutting.'),
                      _buildBulletPoint('3. Use chalk or washable textile pen to trace panels using Page 1 dimensions.'),
                      _buildBulletPoint('4. Allow 1.0 cm (3/8 in) seam allowance beyond labeled panel edges.'),
                      _buildBulletPoint('5. Preserve ribbed neckband and hem bands for reuse as structural binding.'),
                    ],
                  ),
                ),
              ],

              pw.Spacer(),
              _buildPdfFooter(pageNumber: 2, totalPages: 2),
            ],
          );
        },
      ),
    );

    // Trigger print / export dialog
    await Printing.layoutPdf(
      onLayout: (PdfPageFormat format) async => pdf.save(),
      name: 'EcoStitch_Pattern_${garmentId.substring(0, mathMin(8, garmentId.length))}.pdf',
    );
  }

  pw.Widget _buildPdfHeader(String garmentType, String sizeLabel, String garmentId) {
    return pw.Container(
      padding: const pw.EdgeInsets.only(bottom: 12),
      decoration: const pw.BoxDecoration(
        border: pw.Border(bottom: pw.BorderSide(color: gold, width: 1.5)),
      ),
      child: pw.Row(
        mainAxisAlignment: pw.MainAxisAlignment.spaceBetween,
        children: [
          pw.Column(
            crossAxisAlignment: pw.CrossAxisAlignment.start,
            children: [
              pw.Text(
                'EcoStitch',
                style: pw.TextStyle(
                  color: greenDeep,
                  fontSize: 22,
                  fontWeight: pw.FontWeight.bold,
                  letterSpacing: -0.5,
                ),
              ),
              pw.Text(
                'Sustainable Garment Transformation Pattern',
                style: const pw.TextStyle(color: inkSoft, fontSize: 9.5),
              ),
            ],
          ),
          pw.Column(
            crossAxisAlignment: pw.CrossAxisAlignment.end,
            children: [
              pw.Text(
                '${_formatGarmentName(garmentType)} â€¢ Size $sizeLabel',
                style: pw.TextStyle(
                  color: greenDeep,
                  fontSize: 13,
                  fontWeight: pw.FontWeight.bold,
                ),
              ),
              pw.Text(
                'ID: ${garmentId.length > 12 ? garmentId.substring(0, 12) : garmentId}',
                style: const pw.TextStyle(color: inkSoft, fontSize: 8.5),
              ),
            ],
          ),
        ],
      ),
    );
  }

  pw.Widget _buildPanelsVisualGrid(List<PanelItem> panels, bool useInches) {
    return pw.Wrap(
      spacing: 10,
      runSpacing: 10,
      children: panels.map((panel) {
        final dimStr = panel.formattedDimension(useInches);
        return pw.Container(
          width: 160,
          padding: const pw.EdgeInsets.all(10),
          decoration: pw.BoxDecoration(
            color: cream,
            borderRadius: const pw.BorderRadius.all(pw.Radius.circular(8)),
            border: pw.Border.all(color: gold, width: 1),
          ),
          child: pw.Column(
            crossAxisAlignment: pw.CrossAxisAlignment.start,
            children: [
              pw.Row(
                children: [
                  pw.Container(
                    width: 22,
                    height: 22,
                    decoration: const pw.BoxDecoration(
                      shape: pw.BoxShape.circle,
                      color: greenDeep,
                    ),
                    alignment: pw.Alignment.center,
                    child: pw.Text(
                      panel.id,
                      style: pw.TextStyle(
                        color: cream,
                        fontSize: 9,
                        fontWeight: pw.FontWeight.bold,
                      ),
                    ),
                  ),
                  pw.SizedBox(width: 8),
                  pw.Expanded(
                    child: pw.Text(
                      panel.name,
                      style: pw.TextStyle(
                        color: greenDeep,
                        fontSize: 10,
                        fontWeight: pw.FontWeight.bold,
                      ),
                      maxLines: 1,
                    ),
                  ),
                ],
              ),
              pw.SizedBox(height: 6),
              pw.Text(
                'Shape: ${_capitalize(panel.shape.replaceAll("_", " "))}',
                style: const pw.TextStyle(color: inkSoft, fontSize: 8),
              ),
              pw.SizedBox(height: 2),
              pw.Text(
                dimStr,
                style: pw.TextStyle(
                  color: ink,
                  fontSize: 9,
                  fontWeight: pw.FontWeight.bold,
                ),
              ),
            ],
          ),
        );
      }).toList(),
    );
  }

  pw.Widget _buildCuttingTable(List<PanelItem> panels, bool useInches) {
    final unit = useInches ? 'in' : 'cm';

    return pw.TableHelper.fromTextArray(
      headers: ['ID', 'Piece Name', 'Shape', 'Width ($unit)', 'Height ($unit)', 'Cutting Notes'],
      data: panels.map((p) {
        final w = useInches ? p.widthIn : p.widthCm;
        final h = useInches ? p.heightIn : p.heightCm;
        return [
          p.id,
          p.name,
          _capitalize(p.shape.replaceAll('_', ' ')),
          w.toStringAsFixed(1),
          h.toStringAsFixed(1),
          p.notes.isNotEmpty ? p.notes : 'Cut 1 piece',
        ];
      }).toList(),
      headerStyle: pw.TextStyle(
        color: greenDeep,
        fontSize: 9,
        fontWeight: pw.FontWeight.bold,
      ),
      headerDecoration: const pw.BoxDecoration(color: mintTop),
      cellStyle: const pw.TextStyle(color: ink, fontSize: 8.5),
      cellPadding: const pw.EdgeInsets.symmetric(horizontal: 8, vertical: 5),
      border: pw.TableBorder.all(color: PdfColors.grey300, width: 0.5),
    );
  }

  pw.Widget _buildBulletPoint(String text) {
    return pw.Padding(
      padding: const pw.EdgeInsets.only(bottom: 4),
      child: pw.Text(
        text,
        style: const pw.TextStyle(color: ink, fontSize: 9.5),
      ),
    );
  }

  pw.Widget _buildPdfFooter({required int pageNumber, required int totalPages}) {
    return pw.Container(
      padding: const pw.EdgeInsets.only(top: 8),
      decoration: const pw.BoxDecoration(
        border: pw.Border(top: pw.BorderSide(color: PdfColors.grey300, width: 0.5)),
      ),
      child: pw.Row(
        mainAxisAlignment: pw.MainAxisAlignment.spaceBetween,
        children: [
          pw.Text(
            'EcoStitch â€¢ Circular Fashion Blueprint',
            style: const pw.TextStyle(color: inkSoft, fontSize: 8.5),
          ),
          pw.Text(
            'Page $pageNumber of $totalPages',
            style: const pw.TextStyle(color: inkSoft, fontSize: 8.5),
          ),
        ],
      ),
    );
  }

  String _formatGarmentName(String type) {
    const names = {
      't_shirt': 'T-Shirt',
      'sweater': 'Sweater',
      'pants': 'Pants',
      'jeans': 'Jeans',
      'maxi_dress': 'Maxi Dress',
    };
    return names[type] ?? type;
  }

  String _capitalize(String s) {
    if (s.isEmpty) return s;
    return s.split(' ').map((w) => w.isNotEmpty ? '${w[0].toUpperCase()}${w.substring(1)}' : '').join(' ');
  }

  int mathMin(int a, int b) => a < b ? a : b;
}
