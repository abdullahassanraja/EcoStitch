import 'package:flutter/material.dart';

/// Represents an individual garment pattern panel decomposed for upcycling.
class PanelItem {
  final String id;
  final String name;
  final String shape; // 'curved_neckline' | 'trapezoid' | 'rectangle'
  final Map<String, double> dimensionsCm;
  final Map<String, double> dimensionsIn;
  final Rect normalizedRect;
  final String colorHex;
  final String notes;
  final List<Offset> outline;
  final double areaCm2;
  final int quantity;

  const PanelItem({
    required this.id,
    required this.name,
    required this.shape,
    required this.dimensionsCm,
    required this.dimensionsIn,
    required this.normalizedRect,
    required this.colorHex,
    required this.notes,
    this.outline = const [],
    this.areaCm2 = 0,
    this.quantity = 1,
  });

  factory PanelItem.fromJson(Map<String, dynamic> json) {
    final dimsCmRaw = json['dimensions_cm'] as Map<String, dynamic>? ?? {};
    final dimsInRaw = json['dimensions_in'] as Map<String, dynamic>? ?? {};

    final Map<String, double> dimsCm = dimsCmRaw.map(
      (k, v) => MapEntry(k, (v as num).toDouble()),
    );
    final Map<String, double> dimsIn = dimsInRaw.map(
      (k, v) => MapEntry(k, (v as num).toDouble()),
    );

    final normRaw = json['normalized_rect'] as Map<String, dynamic>? ?? {};
    final double nx = (normRaw['x'] as num?)?.toDouble() ?? 0.2;
    final double ny = (normRaw['y'] as num?)?.toDouble() ?? 0.2;
    final double nw = (normRaw['w'] as num?)?.toDouble() ?? 0.6;
    final double nh = (normRaw['h'] as num?)?.toDouble() ?? 0.6;

    return PanelItem(
      id: json['id']?.toString() ?? 'A1',
      name: json['name']?.toString() ?? 'Panel',
      shape: json['shape']?.toString() ?? 'rectangle',
      dimensionsCm: dimsCm,
      dimensionsIn: dimsIn,
      normalizedRect: Rect.fromLTWH(nx, ny, nw, nh),
      colorHex: json['color']?.toString() ?? '#234430',
      notes: json['notes']?.toString() ?? '',
      outline: ((json['outline'] as List?) ?? []).map((p) => Offset((p[0] as num).toDouble(), (p[1] as num).toDouble())).toList(),
      areaCm2: (json['area_cm2'] as num?)?.toDouble() ?? 0,
      quantity: (json['quantity'] as num?)?.toInt() ?? 1,
    );
  }

  Map<String, dynamic> toJson() => {
        'id': id,
        'name': name,
        'shape': shape,
        'dimensions_cm': dimensionsCm,
        'dimensions_in': dimensionsIn,
        'normalized_rect': {
          'x': normalizedRect.left,
          'y': normalizedRect.top,
          'w': normalizedRect.width,
          'h': normalizedRect.height,
        },
        'color': colorHex,
        'notes': notes,
        'outline': outline.map((p) => [p.dx, p.dy]).toList(),
        'area_cm2': areaCm2,
        'quantity': quantity,
      };

  double get widthCm => dimensionsCm['width'] ?? 0.0;
  double get heightCm => dimensionsCm['height'] ?? 0.0;
  double get widthIn => dimensionsIn['width'] ?? 0.0;
  double get heightIn => dimensionsIn['height'] ?? 0.0;

  double get topWidthCm => dimensionsCm['top_width'] ?? widthCm;
  double get bottomWidthCm => dimensionsCm['bottom_width'] ?? widthCm;
  double get topWidthIn => dimensionsIn['top_width'] ?? widthIn;
  double get bottomWidthIn => dimensionsIn['bottom_width'] ?? widthIn;

  Color get displayColor {
    try {
      final hex = colorHex.replaceAll('#', '');
      return Color(int.parse('FF$hex', radix: 16));
    } catch (_) {
      return const Color(0xFF234430);
    }
  }

  String formattedDimension(bool useInches) {
    final unit = useInches ? 'in' : 'cm';
    final w = useInches ? widthIn : widthCm;
    final h = useInches ? heightIn : heightCm;

    if (shape == 'trapezoid' && (dimensionsCm.containsKey('top_width') || dimensionsIn.containsKey('top_width'))) {
      final tw = useInches ? topWidthIn : topWidthCm;
      final bw = useInches ? bottomWidthIn : bottomWidthCm;
      return 'Top: ${tw.toStringAsFixed(1)}$unit × Bot: ${bw.toStringAsFixed(1)}$unit (L: ${h.toStringAsFixed(1)}$unit)';
    }

    return '${w.toStringAsFixed(1)} × ${h.toStringAsFixed(1)} $unit';
  }
}
