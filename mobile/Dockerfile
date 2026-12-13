# Dockerfile — Builder Client Mobile Flutter (Maquette AREA)
# Aligné avec archives/poc/infra : compile l'APK et le dépose dans le volume partagé /apk
FROM ghcr.io/cirruslabs/flutter:3.29.3

WORKDIR /app

COPY pubspec.yaml analysis_options.yaml l10n.yaml ./
COPY lib/l10n/ ./lib/l10n/
RUN flutter pub get

COPY lib/ ./lib/
COPY android/ ./android/
COPY assets/ ./assets/

# Build release de l'APK et copie dans le volume partagé /apk/client.apk
CMD ["sh", "-c", "flutter build apk --release && cp build/app/outputs/flutter-apk/app-release.apk /apk/client.apk && echo 'APK prêt dans /apk/client.apk'"]
