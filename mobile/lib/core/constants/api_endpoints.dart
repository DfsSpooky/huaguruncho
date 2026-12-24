class ApiEndpoints {
  ApiEndpoints._();

  static const String productionBaseUrl = 'https://apih.aquienpasco.com/api/v1';
  static const String localBaseUrl = 'http://127.0.0.1:8000/api/v1';

  static String baseUrl = const String.fromEnvironment(
    'API_URL',
    defaultValue: productionBaseUrl,
  );

  static void setBaseUrl(String newUrl) {
    baseUrl = newUrl;
  }

  static const String googleWebClientId = String.fromEnvironment(
    'GOOGLE_WEB_CLIENT_ID',
    defaultValue:
        '43693750415-nobkgp0bicr69mofe531t0ma39r2rv9r.apps.googleusercontent.com',
  );

  static String get register => '$baseUrl/auth/register/';
  static String get login => '$baseUrl/auth/login/';
  static String get googleLogin => '$baseUrl/auth/google/';
  static String get refresh => '$baseUrl/auth/refresh/';
  static String get profile => '$baseUrl/auth/profile/';
  static String get deleteAccount => '$baseUrl/auth/delete-account/';

  static String get routes => '$baseUrl/routes/';
  static String routeDetail(String uuid) => '$baseUrl/routes/$uuid/';
  static String routeScenes(String uuid) => '$baseUrl/routes/$uuid/scenes/';
  static String routeOfflinePackage(String uuid) => '$baseUrl/routes/$uuid/offline-package/';
  static String sceneDetail(String uuid) => '$baseUrl/scenes/$uuid/';
  static String sceneHotspots(String uuid) => '$baseUrl/scenes/$uuid/hotspots/';
  static String get safetyRecommendations => '$baseUrl/safety-recommendations/';

  static String get biodiversity => '$baseUrl/biodiversity/';
  static String biodiversityDetail(String uuid) => '$baseUrl/biodiversity/$uuid/';

  static String get weatherStations => '$baseUrl/weather-stations/';
  static String get weatherAlerts => '$baseUrl/weather-alerts/';

  static String get audioGuides => '$baseUrl/audio-guides/';
  static String audioGuideDetail(String uuid) => '$baseUrl/audio-guides/$uuid/';

  static String get communityServices => '$baseUrl/community-services/';
  static String get emergencyContacts => '$baseUrl/emergency-contacts/';
  static String get communityPosts => '$baseUrl/community-posts/';
  static String get pointsOfInterest => '$baseUrl/points-of-interest/';
  static String get municipalNotices => '$baseUrl/municipal-notices/';
  static String get expeditions => '$baseUrl/expeditions/';
  static String expeditionCheckout(String uuid) => '$baseUrl/expeditions/$uuid/check-out/';
  static String get serviceReviews => '$baseUrl/service-reviews/';
  static String get badges => '$baseUrl/badges/';
  static String get passportStamps => '$baseUrl/passport-stamps/';

  static String get reports => '$baseUrl/environmental-reports/';
  static String get myReports => '$baseUrl/environmental-reports/me/';
  static String get syncBatch => '$baseUrl/environmental-reports/sync-batch/';
  static String reportEvidences(String uuid) => '$baseUrl/environmental-reports/$uuid/evidences/';

  static String get checkpointEntries => '$baseUrl/checkpoint-entries/';
  static String checkpointCheckout(String uuid) => '$baseUrl/checkpoint-entries/$uuid/check-out/';
  static String get checkpointSyncBatch => '$baseUrl/checkpoint-entries/sync-batch/';
}
