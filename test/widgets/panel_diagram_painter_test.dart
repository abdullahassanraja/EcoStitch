import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:ecostitch/models/panel_item.dart';
import 'package:ecostitch/widgets/panel_diagram_painter.dart';

void main() {
  group('PanelDiagramPainter Widget & Canvas Tests', () {
    final samplePanels = [
      PanelItem(
        id: 'A1',
        name: 'Front Bodice',
        shape: 'curved_neckline',
        dimensionsCm: {'width': 52.0, 'height': 70.0, 'top_width': 44.0, 'bottom_width': 52.0},
        dimensionsIn: {'width': 20.5, 'height': 27.6, 'top_width': 17.3, 'bottom_width': 20.5},
        normalizedRect: const Rect.fromLTWH(0.28, 0.16, 0.44, 0.64),
        colorHex: '#234430',
        notes: 'Cut 1 with curved scoop',
      ),
      PanelItem(
        id: 'B1',
        name: 'Left Sleeve',
        shape: 'trapezoid',
        dimensionsCm: {'width': 24.0, 'height': 22.0, 'top_width': 24.0, 'bottom_width': 18.0},
        dimensionsIn: {'width': 9.4, 'height': 8.7, 'top_width': 9.4, 'bottom_width': 7.1},
        normalizedRect: const Rect.fromLTWH(0.08, 0.20, 0.20, 0.28),
        colorHex: '#3B7A57',
        notes: 'Cut 1 left sleeve',
      ),
      PanelItem(
        id: 'C1',
        name: 'Ribbed Neckband',
        shape: 'rectangle',
        dimensionsCm: {'width': 42.0, 'height': 3.5},
        dimensionsIn: {'width': 16.5, 'height': 1.4},
        normalizedRect: const Rect.fromLTWH(0.38, 0.10, 0.24, 0.06),
        colorHex: '#B98A3E',
        notes: 'Cut 1 cross-grain',
      ),
    ];

    testWidgets('paints successfully without errors for empty panels list', (tester) async {
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: CustomPaint(
              size: const Size(400, 400),
              painter: PanelDiagramPainter(
                panels: const [],
                useInches: false,
              ),
            ),
          ),
        ),
      );

      expect(find.byType(CustomPaint), findsOneWidget);
    });

    testWidgets('paints all three shapes: curved_neckline, trapezoid, rectangle', (tester) async {
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: Center(
              child: SizedBox(
                width: 500,
                height: 500,
                child: CustomPaint(
                  painter: PanelDiagramPainter(
                    panels: samplePanels,
                    useInches: false,
                  ),
                ),
              ),
            ),
          ),
        ),
      );

      expect(find.byType(CustomPaint), findsWidgets);
    });

    testWidgets('renders in imperial inches mode without error', (tester) async {
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: SizedBox(
              width: 500,
              height: 500,
              child: CustomPaint(
                painter: PanelDiagramPainter(
                  panels: samplePanels,
                  useInches: true,
                ),
              ),
            ),
          ),
        ),
      );

      expect(find.byType(CustomPaint), findsOneWidget);
    });

    testWidgets('renders with highlighted selectedPanelId', (tester) async {
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: SizedBox(
              width: 500,
              height: 500,
              child: CustomPaint(
                painter: PanelDiagramPainter(
                  panels: samplePanels,
                  selectedPanelId: 'A1',
                  useInches: false,
                ),
              ),
            ),
          ),
        ),
      );

      expect(find.byType(CustomPaint), findsOneWidget);
    });

    test('shouldRepaint triggers correctly when properties change', () {
      final painter1 = PanelDiagramPainter(panels: samplePanels, useInches: false);
      final painter2 = PanelDiagramPainter(panels: samplePanels, useInches: true);
      final painter3 = PanelDiagramPainter(panels: samplePanels, useInches: false, selectedPanelId: 'A1');
      final painter4 = PanelDiagramPainter(panels: const [], useInches: false);

      expect(painter1.shouldRepaint(painter2), isTrue);
      expect(painter1.shouldRepaint(painter3), isTrue);
      expect(painter1.shouldRepaint(painter4), isTrue);
    });
  });
}
