import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import '../widgets/brand_logo.dart';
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
  bool _dark=false;
  static const _appearanceStorage=FlutterSecureStorage();
  Color get _ink=>_dark?const Color(0xFFEEF2E9):AppTheme.ink;
  Color get _soft=>_dark?const Color(0xFFB0BEAF):AppTheme.inkSoft;
  String get _appearanceKey=>'ecostitch_appearance_${AuthService.instance.user?['id']??'local'}';
  Future<void> _loadAppearance()async{final value=await _appearanceStorage.read(key:_appearanceKey);if(mounted)setState(()=>_dark=value=='dark');}
  Future<void> _toggleAppearance()async{setState(()=>_dark=!_dark);await _appearanceStorage.write(key:_appearanceKey,value:_dark?'dark':'light');}
  List<Map<String,dynamic>> _projects = [];
  String? _projectsError;
  Map<String,dynamic>? _green;

  @override
  void initState() { super.initState(); _loadProjects(); _loadAppearance(); }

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
    return Theme(data:_dark?ThemeData.dark(useMaterial3:true).copyWith(colorScheme:const ColorScheme.dark(primary:Color(0xFFCCFF00),onPrimary:Color(0xFF10160A),surface:Color(0xFF181C1E),onSurface:Color(0xFFEEF2E9))):AppTheme.lightTheme,child:Scaffold(
      body: Container(
        decoration: BoxDecoration(
          color:_dark?const Color(0xFF181C1E):null,
          gradient:_dark?null:AppTheme.backgroundGradient,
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
                      Row(mainAxisAlignment:MainAxisAlignment.end,children:[IconButton(tooltip:_dark?'Switch to light theme':'Switch to dark theme',onPressed:_toggleAppearance,icon:Icon(_dark?Icons.light_mode_outlined:Icons.dark_mode_outlined)),TextButton(onPressed:()=>AuthService.instance.signOut(),child:const Text('Sign out'))]),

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
    ));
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
              style: AppTheme.bodySmall(color:_soft).copyWith(
                fontWeight: FontWeight.w600,
                letterSpacing: 0.2,
              ),
            ),
            const SizedBox(height: 2),
            Text(
              'Welcome back',
              style: AppTheme.headlineSmall(color:_ink).copyWith(
                fontSize: 18,
                fontWeight: FontWeight.w600,
              ),
            ),
          ],
        ),
        const BrandLogo(width:110),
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
      child:DefaultTextStyle.merge(style:const TextStyle(color:Colors.black),child:Column(crossAxisAlignment:CrossAxisAlignment.start,children:[
        Row(mainAxisAlignment:MainAxisAlignment.spaceBetween,children:[
          const Text('GREEN METER',style:TextStyle(fontSize:15,fontWeight:FontWeight.w800)),
          Container(padding:const EdgeInsets.symmetric(horizontal:12,vertical:7),decoration:BoxDecoration(color:const Color(0xFF101610),borderRadius:BorderRadius.circular(24)),child:const Text('Completed upcycles',style:TextStyle(color:Colors.white,fontSize:10,fontWeight:FontWeight.w700))),
        ]),
        const SizedBox(height:18),
        Text(total!=null&&total.toStringAsFixed(2)=='0.00'?'Start greener.':'${total?.toStringAsFixed(2)??'—'} kg',style:const TextStyle(fontSize:40,fontWeight:FontWeight.w800,letterSpacing:-2)),
        const SizedBox(height:8),
        Text(count==0?'Help make the world greener. Give one garment a second life and watch your contribution grow.':'$count completed upcycles. Impact uses estimated or reported garment weights.',style:const TextStyle(fontSize:13,height:1.5)),
        const SizedBox(height:18),const DashedDivider(color:Color(0xFF7C9F16)),
      ])),
    ));
  }

  Future<void> _showGreenDetails() async {
    try{
      final data=await ImpactService.summary();if(!mounted)return;setState(()=>_green=data);
      await showModalBottomSheet<void>(context:context,isScrollControlled:true,builder:(sheetContext)=>SafeArea(child:SingleChildScrollView(padding:const EdgeInsets.all(24),child:Column(mainAxisSize:MainAxisSize.min,crossAxisAlignment:CrossAxisAlignment.start,children:[
        Text('${(data['total_kg'] as num).toStringAsFixed(2)} kg clothing waste diverted',style:const TextStyle(fontSize:24,fontWeight:FontWeight.w800)),
        const SizedBox(height:12),const Text('Only completed upcycles count. Default weights are project estimates; a reported garment weight overrides them.'),
        if((data['events'] as List).isEmpty)const Padding(padding:EdgeInsets.only(top:20),child:Text('Your greener chapter starts with one garment. Complete your first upcycle to see your contribution here.')),
        ...(data['events'] as List).map((event)=>ListTile(contentPadding:EdgeInsets.zero,title:Text(event['product_name'] as String),subtitle:Text('${event['weight_kg']} kg • ${event['weight_basis']=='seeded_estimate'?'Default estimate':'Reported weight'}'),trailing:TextButton(onPressed:()async{await ImpactService.undo(event['garment_id'] as String);if(sheetContext.mounted)Navigator.pop(sheetContext);await _loadProjects();},child:const Text('Undo')))),
      ]))));
    }catch(error){if(mounted)ScaffoldMessenger.of(context).showSnackBar(SnackBar(content:Text(error.toString())));}
  }

  Widget _buildStatStrip() {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 14),
      decoration: BoxDecoration(
        color:_dark?const Color(0xFF242C29):AppTheme.cream.withOpacity(0.7),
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
          style: AppTheme.statValue(color:_ink),
        ),
        const SizedBox(height: 3),
        Text(
          label,
          textAlign: TextAlign.center,
          style: AppTheme.statLabel(color:_soft).copyWith(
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
    final items=[(Icons.home_outlined,'Home'),(Icons.content_cut_outlined,'Projects'),(Icons.storefront_outlined,'Marketplace'),(Icons.person_outline_rounded,'Profile')];
    return SafeArea(top:false,child:Padding(padding:const EdgeInsets.fromLTRB(18,8,18,18),child:Center(heightFactor:1,child:ConstrainedBox(constraints:const BoxConstraints(maxWidth:420),child:Container(
      height:60,padding:const EdgeInsets.all(7),decoration:BoxDecoration(color:const Color(0xFF20211F),borderRadius:BorderRadius.circular(100),boxShadow:const [BoxShadow(color:Color(0x2610150C),blurRadius:28,offset:Offset(0,12))]),
      child:Row(children:List.generate(items.length,(index){
        final selected=_selectedNavIndex==index;final item=items[index];
        return Expanded(flex:selected?27:10,child:Semantics(button:true,selected:selected,label:item.$2,child:Tooltip(message:item.$2,child:Material(color:selected?const Color(0xFFCCFF00):Colors.transparent,borderRadius:BorderRadius.circular(100),child:InkWell(
          borderRadius:BorderRadius.circular(100),onTap:(){if(index==3){context.push('/profile');return;}if(index==2){context.push('/marketplace');return;}setState(()=>_selectedNavIndex=index);},
          child:Padding(padding:const EdgeInsets.symmetric(horizontal:6),child:Row(mainAxisAlignment:MainAxisAlignment.center,children:[Icon(item.$1,size:23,color:selected?const Color(0xFF14190D):const Color(0xFFC4C8BF)),if(selected)...[const SizedBox(width:7),Flexible(child:Text(item.$2,maxLines:1,style:const TextStyle(fontSize:12,fontWeight:FontWeight.w700,color:Color(0xFF14190D))))]])),
        )))));
      })),
    )))));
  }
}
