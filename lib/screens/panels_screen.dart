import '../services/auth_service.dart';
import 'recommendations_screen.dart';
import 'package:pdf/pdf.dart';
import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import '../models/panel_item.dart';
import '../services/panels_service.dart';
import '../services/pdf_export_service.dart';
import '../theme/app_theme.dart';
import '../widgets/panel_diagram_painter.dart';

/// Screen: Panels Screen
/// Features:
/// - Static view: CustomPainter diagram of computed_panels (rectangle, trapezoid, curved neckline)
///   scaled to fit, with panel labels and dimensions in cm/in.
/// - Segmented toggle: "Diagram | AI mockup".
/// - AI mockup view: calls /generate-ai-mockup, displays shimmer loading, and
///   shows "Illustrative only, cut from the diagram" label.
/// - Fallback: If AI mockup is unavailable, shows diagram and informative banner.
/// - Export PDF button: Generates 2-page pattern and mockup PDF.
class PanelsScreen extends StatefulWidget {
  final String garmentId;
  final String garmentType;
  final String sizeLabel;
  final List<PanelItem>? initialPanels;

  const PanelsScreen({
    super.key,
    required this.garmentId,
    this.garmentType = 't_shirt',
    this.sizeLabel = 'M',
    this.initialPanels,
  });

  @override
  State<PanelsScreen> createState() => _PanelsScreenState();
}

class _PanelsScreenState extends State<PanelsScreen> with SingleTickerProviderStateMixin {
  final PanelsService _panelsService = PanelsService.instance;
  final PdfExportService _pdfService = PdfExportService.instance;

  List<PanelItem> _panels = [];
  bool _loadingPanels = true;
  String? _panelsError;

  // View state
  bool _showMockup = false;
  bool _useInches = false;
  String? _selectedPanelId;

  // AI Mockup state
  MockupResponse? _mockupResponse;
  bool _loadingMockup = false;
  Map<String,double> _photoCuts = {};
  bool _isExportingPdf = false;
  bool _letterPaper = false;

  late AnimationController _shimmerController;

  @override
  void initState() {
    super.initState();
    _useInches=AuthService.instance.user?['preferences']?['units']=='in';
    _shimmerController = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 1400),
    )..repeat();

    if (widget.initialPanels != null && widget.initialPanels!.isNotEmpty) {
      _panels = widget.initialPanels!;
      _loadingPanels = false;
    } else {
      _loadPanels();
    }
  }

  @override
  void dispose() {
    _shimmerController.dispose();
    super.dispose();
  }

  Future<void> _loadPanels() async {
    setState(() {
      _loadingPanels = true;
      _panelsError = null;
    });

    try {
      final res = await _panelsService.generatePanels(
        garmentId: widget.garmentId,
        garmentType: widget.garmentType,
        sizeLabel: widget.sizeLabel,
      );

      if (!mounted) return;
      setState(() {
        _panels = res.panels;
        _loadingPanels = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _panelsError = e.toString();
        _loadingPanels = false;
      });
    }
  }

  Future<void> _loadMockup({Map<String,double>? photoCuts}) async {
    if (photoCuts == null && _mockupResponse != null && _mockupResponse!.status == MockupStatus.ready) {
      return;
    }

    setState(() {
      _loadingMockup = true;
    });

    try {
      final res = await _panelsService.generateAIMockup(widget.garmentId,photoCuts:photoCuts);
      if (!mounted) return;
      setState(() {
        _mockupResponse = res;
        _photoCuts = Map<String,double>.from(res.photoCuts);
        _loadingMockup = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _mockupResponse = MockupResponse(
          status: MockupStatus.unavailable,
          message: e.toString(),
        );
        _loadingMockup = false;
      });
    }
  }

  Future<void> _onToggleView(bool showMockup) async {
    setState(() {
      _showMockup = showMockup;
    });

    if (showMockup && _mockupResponse == null && !_loadingMockup) {
      await _loadMockup();
    }
  }

  Future<void> _exportPdf() async {
    if (_isExportingPdf) return;

    setState(() {
      _isExportingPdf = true;
    });

    try {
      await _pdfService.exportPatternPdf(
        garmentId: widget.garmentId,
        garmentType: widget.garmentType,
        sizeLabel: widget.sizeLabel,
        panels: _panels,
        mockupUrl: _mockupResponse?.mockupUrl,
        useInches: _useInches,
        pageFormat: _letterPaper ? PdfPageFormat.letter : PdfPageFormat.a4,
      );
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text('Failed to generate PDF: $e'),
            backgroundColor: const Color(0xFF090D0C),
          ),
        );
      }
    } finally {
      if (mounted) {
        setState(() {
          _isExportingPdf = false;
        });
      }
    }
  }

  Future<void> _showExportPreview() async {
    final save = await showModalBottomSheet<bool>(
      context: context, isScrollControlled: true, backgroundColor: Colors.white,
      shape: const RoundedRectangleBorder(borderRadius: BorderRadius.vertical(top: Radius.circular(24))),
      builder: (sheetContext) => StatefulBuilder(builder: (context, updateSheet) => SafeArea(
        child: Padding(padding: const EdgeInsets.all(22), child: Column(mainAxisSize: MainAxisSize.min, crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          const Text('Pattern export', style: TextStyle(fontSize: 25, fontWeight: FontWeight.w800)),
          const SizedBox(height: 5),
          const Text('Preview and download your sewing pattern.', style: TextStyle(color: Color(0xFF697386))),
          const SizedBox(height: 18),
          Container(padding: const EdgeInsets.all(16), decoration: BoxDecoration(border: Border.all(color: const Color(0xFFE4E7EC)), borderRadius: BorderRadius.circular(14)), child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            const Text('Ec*Stitch', style: TextStyle(color: Color(0xFF123E2D), fontSize: 18)),
            Text('$_garmentDisplayName Pattern', style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 19)),
            Text('Size ${widget.sizeLabel}  |  ${_letterPaper ? "Letter" : "A4"}  |  ${_panels.length} panels'),
            SizedBox(height: MediaQuery.of(context).size.height * .32, child: CustomPaint(size: Size.infinite, painter: PanelDiagramPainter(panels: _panels, useInches: _useInches, outlineOnly: true))),
          ])),
          const SizedBox(height: 12),
          Row(children: [
            Expanded(child: RadioListTile<bool>(title: const Text('A4'), subtitle: const Text('210 × 297 mm'), value: false, groupValue: _letterPaper, activeColor: const Color(0xFF123E2D), onChanged: (_) => updateSheet(() => _letterPaper = false))),
            Expanded(child: RadioListTile<bool>(title: const Text('Letter'), subtitle: const Text('8.5 × 11 in'), value: true, groupValue: _letterPaper, activeColor: const Color(0xFF123E2D), onChanged: (_) => updateSheet(() => _letterPaper = true))),
          ]),
          const Text('Schematic preview • Check all measurements against your garment before cutting.', style: TextStyle(fontSize: 12, color: Color(0xFF697386))),
          const SizedBox(height: 14),
          FilledButton(style: FilledButton.styleFrom(backgroundColor: const Color(0xFF090D0C), padding: const EdgeInsets.all(16)), onPressed: () => Navigator.pop(sheetContext, true), child: const Text('Save PDF  →')),
        ])),
      )),
    );
    if (save == true && mounted) await _exportPdf();
  }

  String get _garmentDisplayName {
    const displayNames = {
      't_shirt': 'T-Shirt',
      'sweater': 'Sweater',
      'pants': 'Pants',
      'jeans': 'Jeans',
      'maxi_dress': 'Maxi Dress',
    };
    return displayNames[widget.garmentType] ?? widget.garmentType;
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.white,
      body: SafeArea(
        child: Column(
          children: [
            // Top Header
            _buildHeader(context),

            // Toggle Bar: "Diagram | AI mockup" & Unit Switcher
            _buildControlBar(),

            // Main Content Area
            Expanded(
              child: _loadingPanels
                  ? const Center(
                      child: CircularProgressIndicator(
                        valueColor: AlwaysStoppedAnimation<Color>(AppTheme.greenDeep),
                      ),
                    )
                  : _panelsError != null
                      ? _buildErrorView()
                      : SingleChildScrollView(
                          physics: const BouncingScrollPhysics(),
                          padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 12),
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.stretch,
                            children: [
                              Container(
                                padding: const EdgeInsets.all(12),
                                decoration: BoxDecoration(color: const Color(0xFFF3FFD4), borderRadius: BorderRadius.circular(12)),
                                child: Text('Estimated panel area: ${_panels.fold<double>(0, (sum, p) => sum + p.areaCm2 * p.quantity).toStringAsFixed(0)} cm². Standard-size template; seam loss, damage and product fit still need checking.', style: const TextStyle(fontSize: 12, height: 1.5)),
                              ),
                              const SizedBox(height: 12),
                              // Diagram or Mockup Display
                              _showMockup ? _buildMockupSection() : _buildDiagramSection(),

                              const SizedBox(height: 18),

                              // Panels Breakdown List
                              _buildPanelsList(),

                              const SizedBox(height: 16),
                            ],
                          ),
                        ),
            ),

            // Bottom Action Bar: Export PDF
            _buildBottomActionBar(),
          ],
        ),
      ),
    );
  }

  Widget _buildHeader(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.fromLTRB(16, 12, 16, 8),
      child: Row(
        children: [
          // Circular Back Button
          Material(
            color: Colors.transparent,
            child: InkWell(
              onTap: () {
                if (context.canPop()) {
                  context.pop();
                } else {
                  context.go('/');
                }
              },
              borderRadius: BorderRadius.circular(24),
              child: Container(
                width: 44,
                height: 44,
                decoration: BoxDecoration(
                  shape: BoxShape.circle,
                  color: AppTheme.mintMid,
                  border: Border.all(
                    color: AppTheme.greenSoft.withOpacity(0.3),
                    width: 1,
                  ),
                ),
                child: const Icon(
                  Icons.arrow_back_ios_new_rounded,
                  size: 18,
                  color: AppTheme.greenDeep,
                ),
              ),
            ),
          ),
          const SizedBox(width: 14),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  'Garment panels',
                  style: AppTheme.headlineMedium(color: AppTheme.greenDeep).copyWith(
                    fontSize: 22,
                    fontWeight: FontWeight.w600,
                  ),
                ),
                const SizedBox(height: 2),
                Text(
                  '$_garmentDisplayName â€¢ Size ${widget.sizeLabel}',
                  style: AppTheme.bodySmall(color: AppTheme.inkSoft).copyWith(
                    fontWeight: FontWeight.w600,
                    fontSize: 13,
                  ),
                ),
              ],
            ),
          ),
          // Unit Switcher (cm | in)
          _buildUnitToggle(),
        ],
      ),
    );
  }

  Widget _buildUnitToggle() {
    return Container(
      decoration: BoxDecoration(
        color: AppTheme.mintTop,
        borderRadius: BorderRadius.circular(20),
        border: Border.all(color: AppTheme.greenSoft.withOpacity(0.4), width: 1),
      ),
      padding: const EdgeInsets.all(2),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          GestureDetector(
            onTap: () => setState(() => _useInches = false),
            child: Container(
              padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
              decoration: BoxDecoration(
                color: !_useInches ? AppTheme.greenDeep : Colors.transparent,
                borderRadius: BorderRadius.circular(16),
              ),
              child: Text(
                'cm',
                style: TextStyle(
                  color: !_useInches ? AppTheme.cream : AppTheme.greenDeep,
                  fontSize: 11,
                  fontWeight: FontWeight.w700,
                ),
              ),
            ),
          ),
          GestureDetector(
            onTap: () => setState(() => _useInches = true),
            child: Container(
              padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
              decoration: BoxDecoration(
                color: _useInches ? AppTheme.greenDeep : Colors.transparent,
                borderRadius: BorderRadius.circular(16),
              ),
              child: Text(
                'in',
                style: TextStyle(
                  color: _useInches ? AppTheme.cream : AppTheme.greenDeep,
                  fontSize: 11,
                  fontWeight: FontWeight.w700,
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildControlBar() {
    return Padding(
      padding: const EdgeInsets.fromLTRB(20, 6, 20, 10),
      child: Container(
        height: 46,
        padding: const EdgeInsets.all(4),
        decoration: BoxDecoration(
          color: AppTheme.mintTop,
          borderRadius: BorderRadius.circular(26),
          border: Border.all(
            color: AppTheme.greenSoft.withOpacity(0.35),
            width: 1,
          ),
        ),
        child: Row(
          children: [
            Expanded(
              child: GestureDetector(
                onTap: () => _onToggleView(false),
                child: AnimatedContainer(
                  duration: const Duration(milliseconds: 180),
                  curve: Curves.easeInOut,
                  decoration: BoxDecoration(
                    color: !_showMockup ? AppTheme.greenDeep : Colors.transparent,
                    borderRadius: BorderRadius.circular(22),
                  ),
                  alignment: Alignment.center,
                  child: Row(
                    mainAxisAlignment: MainAxisAlignment.center,
                    children: [
                      Icon(
                        Icons.architecture_rounded,
                        size: 16,
                        color: !_showMockup ? AppTheme.cream : AppTheme.greenDeep,
                      ),
                      const SizedBox(width: 6),
                      Text(
                        'Diagram',
                        style: TextStyle(
                          color: !_showMockup ? AppTheme.cream : AppTheme.greenDeep,
                          fontSize: 13,
                          fontWeight: FontWeight.w700,
                        ),
                      ),
                    ],
                  ),
                ),
              ),
            ),
            Expanded(
              child: GestureDetector(
                onTap: () => _onToggleView(true),
                child: AnimatedContainer(
                  duration: const Duration(milliseconds: 180),
                  curve: Curves.easeInOut,
                  decoration: BoxDecoration(
                    color: _showMockup ? AppTheme.greenDeep : Colors.transparent,
                    borderRadius: BorderRadius.circular(22),
                  ),
                  alignment: Alignment.center,
                  child: Row(
                    mainAxisAlignment: MainAxisAlignment.center,
                    children: [
                      Icon(
                        Icons.auto_awesome_rounded,
                        size: 16,
                        color: _showMockup ? AppTheme.cream : AppTheme.greenDeep,
                      ),
                      const SizedBox(width: 6),
                      Text(
                        'Photo panels',
                        style: TextStyle(
                          color: _showMockup ? AppTheme.cream : AppTheme.greenDeep,
                          fontSize: 13,
                          fontWeight: FontWeight.w700,
                        ),
                      ),
                    ],
                  ),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildDiagramSection() {
    return Container(
      decoration: BoxDecoration(
        color: const Color(0xFFF3F4F6),
        borderRadius: BorderRadius.circular(20),
        border: Border.all(color: const Color(0xFFE9EBEF), width: 1),
        boxShadow: [
          BoxShadow(
            color: AppTheme.greenDeep.withOpacity(0.08),
            blurRadius: 16,
            offset: const Offset(0, 6),
          ),
        ],
      ),
      child: ClipRRect(
        borderRadius: BorderRadius.circular(19),
        child: AspectRatio(
          aspectRatio: 1.0,
          child: CustomPaint(
            painter: PanelDiagramPainter(
              panels: _panels,
              useInches: _useInches,
              selectedPanelId: _selectedPanelId,
            ),
          ),
        ),
      ),
    );
  }

  Widget _buildMockupSection() {
    // 1. Shimmer loading state while calling /generate-ai-mockup
    if (_loadingMockup) {
      return _buildMockupShimmer();
    }

    // 2. Unavailable state -> Fallback to static diagram + notice banner
    if (_mockupResponse == null || _mockupResponse!.status == MockupStatus.unavailable) {
      return Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          _buildUnavailableBanner(),
          const SizedBox(height: 12),
          _buildDiagramSection(),
        ],
      );
    }

    final url=_mockupResponse!.mockupUrl;
    return Container(decoration:BoxDecoration(color:const Color(0xFFF2F3F5),borderRadius:BorderRadius.circular(18)),child:Column(children:[
      if(url!=null) GestureDetector(
        onTap:()=>showDialog<void>(
          context:context,
          builder:(_)=>Dialog(child:InteractiveViewer(child:Image.network(url,headers:AuthService.headers))),
        ),
        child:AspectRatio(
          aspectRatio:16/9,
          child:Image.network(url,headers:AuthService.headers,fit:BoxFit.contain,errorBuilder:(_,__,___)=>const Center(child:Text('Could not load photo panels'))),
        ),
      ),
      const Padding(padding:EdgeInsets.all(12),child:Text('Suggested photo cuts. Back pieces and hidden layers are not visible. Measurements remain template estimates.',style:TextStyle(fontSize:11,height:1.5))),
      if(_photoCuts.isNotEmpty)_buildPhotoCutControls(),
    ]));
  }

  Widget _buildPhotoCutControls() {
    final bottoms=widget.garmentType=='jeans'||widget.garmentType=='pants';
    final fields=bottoms
      ? [('waistband_split','Waist section',.05,.25),('leg_split','Leg separation',.25,.75)]
      : [('body_left','Left body edge',.02,.44),('body_right','Right body edge',.56,.98),if(widget.garmentType=='maxi_dress')('waist_split','Waist cut',.2,.7)];
    return Padding(padding:const EdgeInsets.all(12),child:Column(crossAxisAlignment:CrossAxisAlignment.stretch,children:[
      const Text('Adjust photo cuts',style:TextStyle(fontWeight:FontWeight.w700)),
      for(final field in fields)Column(crossAxisAlignment:CrossAxisAlignment.start,children:[
        Text('${field.$2} • ${((_photoCuts[field.$1]??field.$3)*100).round()}%',style:const TextStyle(fontSize:12)),
        Slider(value:(_photoCuts[field.$1]??field.$3).clamp(field.$3,field.$4).toDouble(),min:field.$3,max:field.$4,onChanged:_loadingMockup?null:(value)=>setState(()=>_photoCuts[field.$1]=value)),
      ]),
      FilledButton(onPressed:_loadingMockup?null:()=>_loadMockup(photoCuts:Map.from(_photoCuts)),child:const Text('Update photo panels')),
      TextButton(onPressed:_loadingMockup?null:()=>_loadMockup(photoCuts:{}),child:const Text('Reset suggested cuts')),
    ]));
  }

  Widget _buildMockupShimmer() {
    return AnimatedBuilder(
      animation: _shimmerController,
      builder: (context, child) {
        final progress = _shimmerController.value;
        return AspectRatio(
          aspectRatio: 1.0,
          child: Container(
            decoration: BoxDecoration(
              borderRadius: BorderRadius.circular(20),
              border: Border.all(color: AppTheme.greenSoft.withOpacity(0.4), width: 1.5),
              gradient: LinearGradient(
                begin: Alignment(-1.0 + (progress * 2.0), -0.5),
                end: Alignment(1.0 + (progress * 2.0), 0.5),
                colors: const [
                  AppTheme.mintTop,
                  AppTheme.cream,
                  AppTheme.mintTop,
                ],
              ),
            ),
            child: Center(
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  const SizedBox(
                    width: 38,
                    height: 38,
                    child: CircularProgressIndicator(
                      strokeWidth: 2.8,
                      valueColor: AlwaysStoppedAnimation<Color>(AppTheme.greenDeep),
                    ),
                  ),
                  const SizedBox(height: 16),
                  Text(
                    'Generating fabric preview...',
                    style: AppTheme.headlineSmall(color: AppTheme.greenDeep).copyWith(
                      fontSize: 16,
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                  const SizedBox(height: 6),
                  Text(
                    'Mapping cut lines to your uploaded garment',
                    style: AppTheme.bodySmall(color: AppTheme.inkSoft).copyWith(
                      fontSize: 12,
                    ),
                  ),
                ],
              ),
            ),
          ),
        );
      },
    );
  }

  Widget _buildUnavailableBanner() {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
      decoration: BoxDecoration(
        color: AppTheme.gold.withOpacity(0.12),
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: AppTheme.gold.withOpacity(0.5), width: 1),
      ),
      child: Row(
        children: [
          const Icon(Icons.info_outline_rounded, size: 18, color: AppTheme.gold),
          const SizedBox(width: 10),
          Expanded(
            child: Text(
              'Fabric preview is unavailable. Your panel diagram is still available.',
              style: AppTheme.bodySmall(color: AppTheme.ink).copyWith(
                fontWeight: FontWeight.w600,
                fontSize: 12,
              ),
            ),
          ),
          TextButton(
            onPressed: _loadMockup,
            style: TextButton.styleFrom(
              padding: const EdgeInsets.symmetric(horizontal: 8),
              minimumSize: const Size(40, 30),
            ),
            child: Text(
              'Retry',
              style: AppTheme.bodySmall(color: AppTheme.greenDeep).copyWith(
                fontWeight: FontWeight.w700,
                decoration: TextDecoration.underline,
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildPanelsList() {
    if(_showMockup&&_mockupResponse?.status==MockupStatus.ready&&_mockupResponse!.visibleRegions.isNotEmpty){
      return Column(crossAxisAlignment:CrossAxisAlignment.start,children:[
        const Text('Visible photo pieces',style:TextStyle(fontWeight:FontWeight.w700)),
        ..._mockupResponse!.visibleRegions.map((region)=>ListTile(dense:true,leading:Text(region['id'].toString()),title:Text(region['name'].toString()),subtitle:const Text('Actual pixels from your upload'))),
      ]);
    }

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          mainAxisAlignment: MainAxisAlignment.spaceBetween,
          children: [
            Text(
              'Pattern pieces (${_panels.length})',
              style: AppTheme.headlineSmall(color: AppTheme.greenDeep).copyWith(
                fontSize: 16,
                fontWeight: FontWeight.w700,
              ),
            ),
            Text(
              'Select a piece',
              style: AppTheme.bodySmall(color: AppTheme.inkSoft).copyWith(
                fontSize: 11,
              ),
            ),
          ],
        ),
        const SizedBox(height: 10),
        ..._panels.map((panel) {
          final isSelected = _selectedPanelId == panel.id;
          final dimText = panel.formattedDimension(_useInches);

          return GestureDetector(
            onTap: () {
              setState(() {
                _selectedPanelId = isSelected ? null : panel.id;
              });
            },
            child: AnimatedContainer(
              duration: const Duration(milliseconds: 180),
              margin: const EdgeInsets.only(bottom: 8),
              padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
              decoration: BoxDecoration(
                color: isSelected ? const Color(0xFFF3FFD4) : const Color(0xFFF3F4F6),
                borderRadius: BorderRadius.circular(14),
                border: Border.all(
                  color: isSelected ? AppTheme.gold : AppTheme.greenSoft.withOpacity(0.3),
                  width: isSelected ? 1.8 : 1.0,
                ),
              ),
              child: Row(
                children: [
                  // ID badge
                  Container(
                    width: 32,
                    height: 32,
                    decoration: BoxDecoration(
                      borderRadius: BorderRadius.circular(5),
                      color: const Color(0xFF34536E),
                    ),
                    alignment: Alignment.center,
                    child: Text(
                      panel.id,
                      style: const TextStyle(
                        color: const Color(0xFFF3F4F6),
                        fontSize: 12,
                        fontWeight: FontWeight.w800,
                        fontFamily: 'Manrope',
                      ),
                    ),
                  ),
                  const SizedBox(width: 12),
                  // Name and Shape
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          '${panel.name}${panel.quantity > 1 ? ' × ${panel.quantity}' : ''}',
                          style: AppTheme.bodyMedium(color: AppTheme.greenDeep).copyWith(
                            fontWeight: FontWeight.w700,
                            fontSize: 13.5,
                          ),
                        ),
                        const SizedBox(height: 2),
                        Text(
                          panel.notes.isNotEmpty ? panel.notes : 'Shape: ${panel.shape.replaceAll("_", " ")}',
                          style: AppTheme.bodySmall(color: AppTheme.inkSoft).copyWith(
                            fontSize: 11,
                          ),
                        ),
                      ],
                    ),
                  ),
                  // Dimensions
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
                    decoration: BoxDecoration(
                      color: AppTheme.mintTop,
                      borderRadius: BorderRadius.circular(8),
                      border: Border.all(
                        color: AppTheme.greenSoft.withOpacity(0.3),
                        width: 0.8,
                      ),
                    ),
                    child: Text(
                      dimText,
                      style: AppTheme.bodySmall(color: AppTheme.greenDeep).copyWith(
                        fontWeight: FontWeight.w700,
                        fontSize: 11.5,
                      ),
                    ),
                  ),
                ],
              ),
            ),
          );
        }),
      ],
    );
  }

  Widget _buildBottomActionBar() {
    final unavailable=_loadingPanels||_panelsError!=null||_panels.isEmpty;
    return Container(padding:const EdgeInsets.fromLTRB(20,10,20,16),color:Colors.white,child:Column(mainAxisSize:MainAxisSize.min,children:[
      SizedBox(width:double.infinity,height:50,child:FilledButton(
        onPressed:unavailable?null:()=>Navigator.of(context).push(MaterialPageRoute(builder:(_)=>RecommendationsScreen(garmentId:widget.garmentId))),
        style:FilledButton.styleFrom(backgroundColor:const Color(0xFF101610)),
        child:const Text('Find upcycling ideas  →'),
      )),
      const SizedBox(height:6),
      TextButton(onPressed:unavailable||_isExportingPdf?null:_showExportPreview,child:Text(_isExportingPdf?'Building PDF…':'Export source panel PDF')),
    ]));
  }

  Widget _buildErrorView() {
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(28.0),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Icon(Icons.error_outline_rounded, size: 44, color: AppTheme.inkSoft),
            const SizedBox(height: 12),
            Text(
              'Could not generate panels',
              style: AppTheme.headlineSmall(color: AppTheme.greenDeep),
            ),
            const SizedBox(height: 6),
            Text(
              _panelsError ?? 'Unknown error',
              textAlign: TextAlign.center,
              style: AppTheme.bodySmall(color: AppTheme.inkSoft),
            ),
            const SizedBox(height: 18),
            ElevatedButton(
              onPressed: _loadPanels,
              style: ElevatedButton.styleFrom(
                backgroundColor: const Color(0xFF090D0C),
                foregroundColor: AppTheme.cream,
                shape: const StadiumBorder(),
              ),
              child: const Text('Try Again'),
            ),
          ],
        ),
      ),
    );
  }
}
