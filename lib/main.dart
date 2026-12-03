import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:go_router/go_router.dart';
import 'screens/home_screen.dart';
import 'screens/auth_screen.dart';
import 'screens/account_screen.dart';
import 'screens/marketplace_screen.dart';
import 'services/auth_service.dart';
import 'screens/capture_screen.dart';
import 'screens/garment_type_screen.dart';
import 'screens/panels_screen.dart';
import 'screens/size_selector_screen.dart';
import 'models/panel_item.dart';
import 'theme/app_theme.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();

  // Configure system status bar styling
  SystemChrome.setSystemUIOverlayStyle(
    const SystemUiOverlayStyle(
      statusBarColor: Colors.transparent,
      statusBarIconBrightness: Brightness.dark,
      statusBarBrightness: Brightness.light,
    ),
  );

  // SQLite and file persistence are provided by the local FastAPI backend.
  await AuthService.instance.initialize();
  runApp(const EcoStitchApp());
}

/// GoRouter configuration for simple, robust navigation
final GoRouter _router = GoRouter(
  initialLocation: '/',
  refreshListenable:AuthService.instance,
  redirect:(context,state){
    if(!AuthService.instance.signedIn&&state.uri.path!='/sign-in')return '/sign-in';
    if(AuthService.instance.signedIn){
      if(AuthService.instance.user?['profile_complete']==false&&state.uri.path!='/complete-profile')return '/complete-profile';
      if(AuthService.instance.user?['profile_complete']!=false&&(state.uri.path=='/sign-in'||state.uri.path=='/complete-profile'))return '/';
    }
    return null;
  },
  routes: [
    GoRoute(path:'/sign-in',builder:(context,state)=>const AuthScreen()),
    GoRoute(path:'/complete-profile',builder:(context,state)=>const AccountScreen(onboarding:true)),
    GoRoute(path:'/profile',builder:(context,state)=>const AccountScreen()),
    GoRoute(path:'/marketplace',builder:(context,state)=>const MarketplaceScreen()),
    GoRoute(
      path: '/',
      builder: (BuildContext context, GoRouterState state) {
        return const HomeScreen();
      },
    ),
    GoRoute(
      path: '/garment-type',
      builder: (BuildContext context, GoRouterState state) {
        return const GarmentTypeScreen();
      },
    ),
    GoRoute(
      path: '/size-selector',
      builder: (BuildContext context, GoRouterState state) {
        final garmentType = state.extra as String? ?? 't_shirt';
        return SizeSelectorScreen(garmentType: garmentType);
      },
    ),
    GoRoute(
      path: '/capture',
      builder: (BuildContext context, GoRouterState state) {
        final extras = state.extra as Map<String, dynamic>?;
        return CaptureScreen(
          garmentType: extras?['garment_type'] as String?,
          sizeLabel: extras?['size_label'] as String?,
        );
      },
    ),
    GoRoute(
      path: '/panels',
      builder: (BuildContext context, GoRouterState state) {
        final extras = state.extra as Map<String, dynamic>?;
        return PanelsScreen(
          garmentId: extras?['garment_id'] as String? ?? 'sample-garment-id',
          garmentType: extras?['garment_type'] as String? ?? 't_shirt',
          sizeLabel: extras?['size_label'] as String? ?? 'M',
          initialPanels: extras?['panels'] as List<PanelItem>?,
        );
      },
    ),
  ],
);

/// Root Application Widget
class EcoStitchApp extends StatelessWidget {
  const EcoStitchApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp.router(
      title: 'EcoStitch',
      debugShowCheckedModeBanner: false,
      theme: AppTheme.lightTheme,
      routerConfig: _router,
    );
  }
}
