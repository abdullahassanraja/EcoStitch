import '../services/auth_service.dart';
import '../services/impact_service.dart';
import 'dart:convert';
import 'package:http/http.dart' as http;
import '../config/api_config.dart';
import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import '../theme/app_theme.dart';
import '../widgets/dashed_stitch.dart';

/// Screen 1 — Home Dashboard
/// Artisanal eco-craft dashboard showcasing rescued fabric impact,
/// stats strip with fabric cutting line dividers, primary transformation CTA,
/// and horizontal recent projects gallery.
class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key});

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  int _selectedNavIndex = 0;
  List<Map<String,dynamic>> _projects = [];
  String? _projectsError;
  Map<String,dynamic>? _green;

  @override
  void initState() { super.initState(); _loadProjects(); }

  Future<void> _loadProjects() async {
    try {
      final response = await AuthService.client.get(Uri.parse('${ApiConfig.baseUrl}/local/garments')).timeout(const Duration(seconds: 15));
      if (response.statusCode != 200) throw Exception('Local database unavailable');
      final projects = (jsonDecode(response.body) as List).map((p) => Map<String,dynamic>.from(p)).toList();
      final green=await ImpactService.summary();
      if (mounted) setState(() { _projects=projects; _green=green; _projectsError=null; });
    } catch (_) {
      if (mounted) setState(() => _projectsError='Local database unavailable. Start the backend and refresh.');
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: Container(
        decoration: const BoxDecoration(
          gradient: AppTheme.backgroundGradient,
        ),
        child: SafeArea(
          bottom: false,
          child: Column(
            children: [
              Expanded(
                child: SingleChildScrollView(
                  physics: const BouncingScrollPhysics(),
                  padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 16),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      // Top Row: Greeting & Brand Mark
                      _buildTopHeader(),
                      Align(alignment:Alignment.centerRight,child:TextButton(onPressed:()=>AuthService.instance.signOut(),child:const Text('Sign out'))),

                      const SizedBox(height: 24),

                      // Hero "Swing Tag" Card
                      _buildHeroSwingTagCard(),

                      const SizedBox(height: 20),

                      // Stat Strip (separated by vertical dashed lines, no boxes)
                      _buildStatStrip(),

                      const SizedBox(height: 28),

                      // Primary CTA Button: "Start a transformation"
                      _buildPrimaryCTA(context),
                      const SizedBox(height:16),
                      OutlinedButton.icon(onPressed:()=>context.push('/marketplace'),icon:const Icon(Icons.storefront_outlined),label:const Text('Explore the second-life marketplace')),

                      const SizedBox(height: 32),

                      // Recent Projects Section Header & Horizontal Scrolling Row
                      _buildRecentProjectsSection(),

                      const SizedBox(height: 24),
                    ],
                  ),
                ),
              ),

              // Bottom Navigation Bar
              _buildBottomNavigationBar(),
            ],
          ),
        ),
      ),
    );
  }

  /// Top Row: Greeting text left + Brand Mark & "EcoStitch" right
  Widget _buildTopHeader() {
    return Row(
      mainAxisAlignment: MainAxisAlignment.spaceBetween,
      crossAxisAlignment: CrossAxisAlignment.center,
      children: [
        Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              'Good afternoon',
              style: AppTheme.bodySmall(color: AppTheme.inkSoft).copyWith(
                fontWeight: FontWeight.w600,
                letterSpacing: 0.2,
              ),
            ),
            const SizedBox(height: 2),
            Text(
              'Welcome back',
              style: AppTheme.headlineSmall(color: AppTheme.ink).copyWith(
                fontSize: 18,
                fontWeight: FontWeight.w600,
              ),
            ),
          ],
        ),
        // Brand Mark (leaf/needle circular badge) + "EcoStitch" in Fraunces
        Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            Container(
              width: 32,
              height: 32,
              decoration: BoxDecoration(
                shape: BoxShape.circle,
                color: AppTheme.greenDeep,
                boxShadow: [
                  BoxShadow(
                    color: AppTheme.greenDeep.withOpacity(0.2),
                    offset: const Offset(0, 2),
                    blurRadius: 6,
                  ),
                ],
              ),
              child: const Center(
                child: Icon(
                  Icons.eco_rounded,
                  size: 18,
                  color: AppTheme.cream,
                ),
              ),
            ),
            const SizedBox(width: 8),
            Text(
              'EcoStitch',
              style: AppTheme.brandWordmark(color: AppTheme.greenDeep),
            ),
          ],
        ),
      ],
    );
  }

  /// Hero "Swing Tag" Card
  /// - Garment swing tag with punch-hole top-left
  /// - Label "FABRIC RESCUED SO FAR" in small caps-free text
  /// - Big Fraunces number "3.2 kg"
  /// - One-line subtitle
  /// - Dashed cream cutting line along the bottom edge
  Widget _buildHeroSwingTagCard() {
    final total=(_green?['total_kg'] as num?)?.toDouble();
    final count=(_green?['completed_upcycles'] as num?)?.toInt()??0;
    return GestureDetector(onTap:_showGreenDetails,child:Container(
      padding:const EdgeInsets.all(24),
      decoration:BoxDecoration(color:const Color(0xFFCCFF00),borderRadius:BorderRadius.circular(28)),
      child:Column(crossAxisAlignment:CrossAxisAlignment.start,children:[
        Row(mainAxisAlignment:MainAxisAlignment.spaceBetween,children:[
          const Text('GREEN METER',style:TextStyle(fontSize:15,fontWeight:FontWeight.w800)),
          Container(padding:const EdgeInsets.symmetric(horizontal:12,vertical:7),decoration:BoxDecoration(color:const Color(0xFF101610),borderRadius:BorderRadius.circular(24)),child:const Text('Completed upcycles',style:TextStyle(color:Colors.white,fontSize:10,fontWeight:FontWeight.w700))),
        ]),
        const SizedBox(height:18),
        Text('${total?.toStringAsFixed(2)??'—'} kg',style:const TextStyle(fontSize:48,fontWeight:FontWeight.w800,letterSpacing:-2)),
        const SizedBox(height:8),
        Text(count==0?'Finish an upcycle to start tracking clothing waste diverted.':'$count completed upcycles. Impact uses estimated or reported garment weights.',style:const TextStyle(fontSize:13,height:1.5)),
        const SizedBox(height:18),const DashedDivider(color:Color(0xFF7C9F16)),
      ]),
    ));
  }

  Future<void> _showGreenDetails() async {
    try{
      final data=await ImpactService.summary();if(!mounted)return;setState(()=>_green=data);
      await showModalBottomSheet<void>(context:context,isScrollControlled:true,builder:(sheetContext)=>SafeArea(child:SingleChildScrollView(padding:const EdgeInsets.all(24),child:Column(mainAxisSize:MainAxisSize.min,crossAxisAlignment:CrossAxisAlignment.start,children:[
        Text('${(data['total_kg'] as num).toStringAsFixed(2)} kg clothing waste diverted',style:const TextStyle(fontSize:24,fontWeight:FontWeight.w800)),
        const SizedBox(height:12),const Text('Only completed upcycles count. Default weights are project estimates; a reported garment weight overrides them.'),
        if((data['events'] as List).isEmpty)const Padding(padding:EdgeInsets.only(top:20),child:Text('No completed upcycles yet.')),
        ...(data['events'] as List).map((event)=>ListTile(contentPadding:EdgeInsets.zero,title:Text(event['product_name'] as String),subtitle:Text('${event['weight_kg']} kg • ${event['weight_basis']=='seeded_estimate'?'Default estimate':'Reported weight'}'),trailing:TextButton(onPressed:()async{await ImpactService.undo(event['garment_id'] as String);if(sheetContext.mounted)Navigator.pop(sheetContext);await _loadProjects();},child:const Text('Undo')))),
      ]))));
    }catch(error){if(mounted)ScaffoldMessenger.of(context).showSnackBar(SnackBar(content:Text(error.toString())));}
  }

  Widget _buildStatStrip() {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 14),
      decoration: BoxDecoration(
        color: AppTheme.cream.withOpacity(0.7),
        borderRadius: BorderRadius.circular(16),
        border: Border.all(
          color: AppTheme.greenSoft.withOpacity(0.2),
          width: 1,
        ),
      ),
      child: IntrinsicHeight(
        child: Row(
          mainAxisAlignment: MainAxisAlignment.spaceEvenly,
          children: [
            Expanded(
              child: _buildStatItem('${_projects.length}', 'Saved garments'),
            ),
            const DashedDivider(
              direction: Axis.vertical,
              dashLength: 4,
              dashGap: 3,
              strokeWidth: 1.2,
              color: AppTheme.greenSoft,
            ),
            Expanded(
              child: _buildStatItem('${_projects.where((p) => p['computed_panels'] != null).length}', 'With panels'),
            ),
            const DashedDivider(
              direction: Axis.vertical,
              dashLength: 4,
              dashGap: 3,
              strokeWidth: 1.2,
              color: AppTheme.greenSoft,
            ),
            Expanded(
              child: _buildStatItem('${_projects.map((p) => p['garment_type']).toSet().length}', 'Types saved'),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildStatItem(String value, String label) {
    return Column(
      mainAxisSize: MainAxisSize.min,
      mainAxisAlignment: MainAxisAlignment.center,
      children: [
        Text(
          value,
          style: AppTheme.statValue(color: AppTheme.greenDeep),
        ),
        const SizedBox(height: 3),
        Text(
          label,
          textAlign: TextAlign.center,
          style: AppTheme.statLabel(color: AppTheme.inkSoft).copyWith(
            fontSize: 10.5,
          ),
        ),
      ],
    );
  }

  /// Primary CTA Button: Full width, pill-shaped, greenDeep background, cream text,
  /// label "Start a transformation" with right-pointing arrow icon. Navigates to Capture screen.
  Widget _buildPrimaryCTA(BuildContext context) {
    return SizedBox(
      width: double.infinity,
      height: 56,
      child: ElevatedButton(
        onPressed: () {
          context.push('/garment-type');
        },
        style: ElevatedButton.styleFrom(
          backgroundColor: AppTheme.greenDeep,
          foregroundColor: AppTheme.cream,
          elevation: 2,
          shadowColor: AppTheme.greenDeep.withOpacity(0.3),
          shape: const StadiumBorder(),
          padding: const EdgeInsets.symmetric(horizontal: 24),
        ),
        child: Row(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Text(
              'Start a transformation',
              style: AppTheme.buttonText(color: AppTheme.cream).copyWith(
                fontSize: 16,
              ),
            ),
            const SizedBox(width: 10),
            const Icon(
              Icons.arrow_forward_rounded,
              color: AppTheme.cream,
              size: 20,
            ),
          ],
        ),
      ),
    );
  }

  /// "Recent projects" section: horizontal scrolling row of rounded-rect cards
  /// with gradient fills and a dashed bottom border, each labeled with placeholder project names.
  Widget _buildRecentProjectsSection() {
    return Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
      Row(mainAxisAlignment: MainAxisAlignment.spaceBetween, children: [
        const Text('Saved local projects', style: TextStyle(fontSize:19, fontWeight:FontWeight.w700)),
        TextButton(onPressed:_loadProjects,child:const Text('Refresh')),
      ]),
      if (_projectsError != null) Text(_projectsError!)
      else if (_projects.isEmpty) const Text('Your saved garments will appear here.')
      else ..._projects.map((project) => Card(child: ListTile(
        leading:const Icon(Icons.checkroom_outlined),
        title:Text('${project['garment_type'].toString().replaceAll('_',' ')} • ${project['size_label']}'),
        subtitle:Text(project['status'].toString().replaceAll('_',' ')),
        trailing:const Icon(Icons.chevron_right),
        onTap:() async { await context.push('/panels',extra:{'garment_id':project['id'], 'garment_type':project['garment_type'],'size_label':project['size_label']}); if(mounted)await _loadProjects(); },
      ))),
    ]);
  }

  Widget _buildBottomNavigationBar() {
    final navItems = [
      {'icon': Icons.home_outlined, 'activeIcon': Icons.home_rounded, 'label': 'Home'},
      {'icon': Icons.content_cut_outlined, 'activeIcon': Icons.content_cut_rounded, 'label': 'Projects'},
      {'icon': Icons.storefront_outlined, 'activeIcon': Icons.storefront_rounded, 'label': 'Marketplace'},
      {'icon': Icons.person_outline_rounded, 'activeIcon': Icons.person_rounded, 'label': 'Profile'},
    ];

    return Container(
      decoration: BoxDecoration(
        color: AppTheme.cream,
        border: Border(
          top: BorderSide(
            color: AppTheme.greenSoft.withOpacity(0.2),
            width: 1,
          ),
        ),
        boxShadow: [
          BoxShadow(
            color: Colors.black.withOpacity(0.04),
            offset: const Offset(0, -3),
            blurRadius: 10,
          ),
        ],
      ),
      child: SafeArea(
        top: false,
        child: Padding(
          padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 6),
          child: Row(
            mainAxisAlignment: MainAxisAlignment.spaceAround,
            children: List.generate(navItems.length, (index) {
              final isSelected = _selectedNavIndex == index;
              final item = navItems[index];
              return InkWell(
                onTap: () {
                  if(index==3){context.push('/profile');return;}
                  if(index==2){context.push('/marketplace');return;}
                  setState(() {
                    _selectedNavIndex = index;
                  });
                },
                borderRadius: BorderRadius.circular(12),
                child: Padding(
                  padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 6),
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Icon(
                        isSelected ? (item['activeIcon'] as IconData) : (item['icon'] as IconData),
                        size: 22,
                        color: isSelected ? AppTheme.greenDeep : AppTheme.inkSoft,
                      ),
                      const SizedBox(height: 3),
                      Text(
                        item['label'] as String,
                        style: AppTheme.bodySmall(
                          color: isSelected ? AppTheme.greenDeep : AppTheme.inkSoft,
                        ).copyWith(
                          fontSize: 10.5,
                          fontWeight: isSelected ? FontWeight.w700 : FontWeight.w500,
                        ),
                      ),
                    ],
                  ),
                ),
              );
            }),
          ),
        ),
      ),
    );
  }
}
