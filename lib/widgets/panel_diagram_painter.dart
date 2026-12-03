import 'dart:math' as math;
import 'package:flutter/material.dart';
import '../models/panel_item.dart';
import '../theme/app_theme.dart';

/// CustomPainter that renders a technical pattern diagram of garment panels.
/// Supports curved neckline, trapezoid, and rectangle shapes with dashed cut-lines,
/// swing-tag identification badges, and dimension annotations in cm or inches.
class PanelDiagramPainter extends CustomPainter {
  final List<PanelItem> panels;
  final bool useInches;
  final bool outlineOnly;
  final String? selectedPanelId;

  PanelDiagramPainter({
    required this.panels,
    this.useInches = false,
    this.outlineOnly = false,
    this.selectedPanelId,
  });

  @override
  void paint(Canvas canvas, Size size) {
    if (size.width <= 0 || size.height <= 0) return;

    // 1. Draw subtle cutting-mat grid background
    _drawCuttingMatGrid(canvas, size);

    if (panels.isEmpty) {
      _drawEmptyState(canvas, size);
      return;
    }

    const double padding = 20.0;
    final double drawW = size.width - (padding * 2);
    final double drawH = size.height - (padding * 2);

    for (int i = 0; i < panels.length; i++) {
      final panel = panels[i];
      final isSelected = selectedPanelId == panel.id;

      final norm = panel.normalizedRect;
      final Rect pRect = Rect.fromLTWH(
        padding + (norm.left * drawW),
        padding + (norm.top * drawH),
        norm.width * drawW,
        norm.height * drawH,
      );

      final Path path = _buildPanelPath(panel, pRect);

      if (!outlineOnly) canvas.drawShadow(path, Colors.black.withOpacity(0.18), 2, false);
      canvas.drawPath(path, Paint()..color = outlineOnly ? Colors.white : const Color(0xFF34536E));
      canvas.save();
      canvas.clipPath(path);
      final weave = Paint()..color = Colors.white.withOpacity(outlineOnly ? 0 : 0.12)..strokeWidth = 0.6;
      for (double x = pRect.left - pRect.height; x < pRect.right; x += 3) {
        canvas.drawLine(Offset(x, pRect.bottom), Offset(x + pRect.height, pRect.top), weave);
      }
      canvas.restore();
      canvas.drawPath(path, Paint()..color = isSelected ? const Color(0xFFC5FF00) : const Color(0xFF20384B)..style = PaintingStyle.stroke..strokeWidth = isSelected ? 2.5 : 1.2);
      // Inset stitching follows the same silhouette as the outer edge.
      canvas.save();
      canvas.translate(pRect.center.dx, pRect.center.dy);
      canvas.scale(math.max(0.5, (pRect.width - 7) / pRect.width), math.max(0.5, (pRect.height - 7) / pRect.height));
      canvas.translate(-pRect.center.dx, -pRect.center.dy);
      _drawDashedPath(canvas: canvas, path: path, color: outlineOnly ? const Color(0xFF79818A) : const Color(0xFFDCE5EC), strokeWidth: 0.9, dashLength: 3, dashGap: 2);
      canvas.restore();
      _drawPanelBadge(canvas, panel, pRect.center);

      // Dimension Annotations (Width & Height)
      _drawDimensionLabels(canvas, panel, pRect);
    }
  }

  Path _buildPanelPath(PanelItem panel, Rect rect) {
    final path = Path();
    if (panel.outline.isNotEmpty) {
      path.moveTo(rect.left + panel.outline.first.dx * rect.width, rect.top + panel.outline.first.dy * rect.height);
      for (final point in panel.outline.skip(1)) {
        path.lineTo(rect.left + point.dx * rect.width, rect.top + point.dy * rect.height);
      }
      path.close();
      return path;
    }
    if (panel.name.contains('Leg')) {
      path.moveTo(rect.left + rect.width * .14, rect.top);
      path.lineTo(rect.right - rect.width * .20, rect.top);
      path.quadraticBezierTo(rect.right - rect.width * .22, rect.top + rect.height * .18, rect.right, rect.top + rect.height * .24);
      path.lineTo(rect.right - rect.width * .13, rect.bottom);
      path.lineTo(rect.left, rect.bottom);
      path.close();
      return path;
    }
    switch (panel.shape) {
      case 'curved_neckline':
        final double neckY = rect.top + (rect.height * 0.16);
        final double scoopY = rect.top + (rect.height * 0.32);
        path.moveTo(rect.left, neckY);
        path.lineTo(rect.left + (rect.width * 0.32), neckY);
        path.quadraticBezierTo(
          rect.center.dx,
          scoopY,
          rect.left + (rect.width * 0.68),
          neckY,
        );
        path.lineTo(rect.right, neckY);
        path.lineTo(rect.right, rect.bottom);
        path.lineTo(rect.left, rect.bottom);
        path.close();
        break;

      case 'trapezoid':
        final double topW = panel.dimensionsCm['top_width'] ?? panel.widthCm;
        final double botW = panel.dimensionsCm['bottom_width'] ?? panel.widthCm;
        final double ratio = (topW / (botW > 0 ? botW : 1.0)).clamp(0.4, 1.6);

        if (ratio <= 1.0) {
          final double inset = rect.width * (1.0 - ratio) * 0.5;
          path.moveTo(rect.left + inset, rect.top);
          path.lineTo(rect.right - inset, rect.top);
          path.lineTo(rect.right, rect.bottom);
          path.lineTo(rect.left, rect.bottom);
        } else {
          final double inset = rect.width * (1.0 - (1.0 / ratio)) * 0.5;
          path.moveTo(rect.left, rect.top);
          path.lineTo(rect.right, rect.top);
          path.lineTo(rect.right - inset, rect.bottom);
          path.lineTo(rect.left + inset, rect.bottom);
        }
        path.close();
        break;

      case 'rectangle':
      default:
        path.addRRect(
          RRect.fromRectAndRadius(rect, const Radius.circular(4)),
        );
        break;
    }
    return path;
  }

  void _drawDashedPath({
    required Canvas canvas,
    required Path path,
    required Color color,
    required double strokeWidth,
    required double dashLength,
    required double dashGap,
  }) {
    final paint = Paint()
      ..color = color
      ..strokeWidth = strokeWidth
      ..style = PaintingStyle.stroke;

    final metrics = path.computeMetrics();
    for (final metric in metrics) {
      double distance = 0.0;
      while (distance < metric.length) {
        final double end = math.min(distance + dashLength, metric.length);
        final segment = metric.extractPath(distance, end);
        canvas.drawPath(segment, paint);
        distance += dashLength + dashGap;
      }
    }
  }

  void _drawPanelBadge(Canvas canvas, PanelItem panel, Offset center) {
    // Text ID
    final tp = TextPainter(
      text: TextSpan(
        text: panel.id,
        style: TextStyle(
          color: outlineOnly ? Colors.black : Colors.white,
          fontSize: 12,
          fontWeight: FontWeight.w700,
          fontFamily: 'Manrope',
        ),
      ),
      textDirection: TextDirection.ltr,
    )..layout();

    tp.paint(
      canvas,
      Offset(center.dx - (tp.width / 2), center.dy - (tp.height / 2)),
    );
  }

  void _drawDimensionLabels(Canvas canvas, PanelItem panel, Rect rect) {
    final unit = useInches ? 'in' : 'cm';
    final double wVal = useInches ? panel.widthIn : panel.widthCm;
    final double hVal = useInches ? panel.heightIn : panel.heightCm;

    // Width label (Bottom Edge)
    final wText = '${wVal.toStringAsFixed(1)} $unit';
    final wPainter = TextPainter(
      text: TextSpan(
        text: wText,
        style: TextStyle(
          color: AppTheme.inkSoft.withOpacity(0.85),
          fontSize: 9.5,
          fontWeight: FontWeight.w700,
          fontFamily: 'Manrope',
        ),
      ),
      textDirection: TextDirection.ltr,
    )..layout();

    final Offset wOffset = Offset(
      rect.center.dx - (wPainter.width / 2),
      rect.top - wPainter.height - 5,
    );
    wPainter.paint(canvas, wOffset);

    // Height label (Right Edge)
    if (rect.height > 60) {
      final hText = '${hVal.toStringAsFixed(1)} $unit';
      final hPainter = TextPainter(
        text: TextSpan(
          text: hText,
          style: TextStyle(
            color: AppTheme.inkSoft.withOpacity(0.85),
            fontSize: 9.5,
            fontWeight: FontWeight.w700,
            fontFamily: 'Manrope',
          ),
        ),
        textDirection: TextDirection.ltr,
      )..layout();

      final Offset hOffset = Offset(
        math.min(rect.right + 3, rect.left + rect.width - hPainter.width - 2),
        rect.center.dy - (hPainter.height / 2),
      );
      hPainter.paint(canvas, hOffset);
    }
  }

  void _drawCuttingMatGrid(Canvas canvas, Size size) {
    canvas.drawRect(Offset.zero & size, Paint()..color = outlineOnly ? Colors.white : const Color(0xFFF0F1F4));
  }

  void _drawEmptyState(Canvas canvas, Size size) {
    final tp = TextPainter(
      text: const TextSpan(
        text: 'No panel data available',
        style: TextStyle(
          color: AppTheme.inkSoft,
          fontSize: 14,
          fontFamily: 'Manrope',
        ),
      ),
      textDirection: TextDirection.ltr,
    )..layout();

    tp.paint(
      canvas,
      Offset((size.width - tp.width) / 2, (size.height - tp.height) / 2),
    );
  }

  @override
  bool shouldRepaint(PanelDiagramPainter oldDelegate) {
    return outlineOnly != oldDelegate.outlineOnly || panels != oldDelegate.panels ||
        useInches != oldDelegate.useInches ||
        selectedPanelId != oldDelegate.selectedPanelId;
  }
}
