# Android development setup contract

The application/tooling does not exist yet. P0 creates and verifies this interface,
then records exact tested versions and commands. Do not claim planned scripts run.

## Baseline

Native Kotlin, Jetpack Compose/Material 3, Room with KSP, coroutines/StateFlow,
AndroidX lifecycle and navigation. One application module, Kotlin DSL, Gradle
version catalog, Gradle wrapper and dependency verification metadata/locking where
supported. minSdk 26 is the selected prototype floor; verify target/compile SDK
against the chosen stable toolchain. No preview/alpha dependency unless justified
by a concrete need and recorded before adoption.

Use a current compatible stable Android Studio template, then pin every version
in gradle/libs.versions.toml and gradle-wrapper.properties. Do not mix remembered
old plugin recipes with a new AGP template. Record Android Studio, AGP, Gradle,
JDK, Kotlin/Compose plugin, Compose BOM, Room, KSP and SDK versions in this file.
Use JDK 17 where the chosen supported AGP matrix permits; otherwise document the
required compatible JDK. No dynamic versions, snapshots or "latest.release".

Official [AGP compatibility](https://developer.android.com/build/releases/gradle-plugin)
is the source for Gradle/JDK/SDK requirements. Check
[Room setup](https://developer.android.com/training/data-storage/room) at bootstrap:
artifact/compiler instructions can change between major releases. Do not guess pins.

## Files P0 supplies

settings.gradle.kts, root/module build.gradle.kts, gradle/libs.versions.toml,
gradle-wrapper.properties + wrapper scripts/JAR, .gitignore, local.properties.example,
app manifest, one app module, schemas export directory and scripts/doctor.ps1
(with a documented POSIX equivalent or explicit platform limitation).

Package/application ID: com.rokkad.prototype.loans; visible name: Rokkad Loans Demo.
It must not collide with any maintained/installed production application. Keep
signing keys, local.properties, sdk paths, build outputs and private exports ignored.

Doctor reports SDK/JDK/wrapper/emulator readiness and practical fixes without
changing machine-global configuration or dumping unrelated environment variables.

## Intended setup (agent must verify and document)

1. Install compatible stable Android Studio and its Android SDK/platform tools.
2. Open this new project, choose the recorded Gradle JDK, install its compile SDK.
3. Create a supported emulator or connect an authorized debug device; record API,
   device profile and screen size. No Google/Firebase account should be necessary.
4. Windows PowerShell:
~~~powershell
.\gradlew.bat --version
.\gradlew.bat :app:assembleDebug
.\gradlew.bat :app:testDebugUnitTest :app:lintDebug
.\gradlew.bat :app:connectedDebugAndroidTest
adb install -r app\build\outputs\apk\debug\app-debug.apk
~~~
POSIX uses ./gradlew with the same tasks. Installation is only to the selected
development emulator/device; never silently uninstall/clear another app.
Document first launch, explicit synthetic seed and demo navigation.

JVM tests require no emulator; Room/device/Compose/recreation tests do. If a device
is unavailable, finish pure logic and compilation, record missing gates and give
exact remaining commands. Do not label the prototype device-verified.

## Persistence and troubleshooting

Room database is in app-private storage; schema migrations are versioned and
exported. No fallbackToDestructiveMigration or auto-reset on launch. Tests use
isolated DB names and clean their own fixtures only. A debug reset command, if
provided, is explicit, confirmed and restricted to the synthetic demo database.

Document Gradle JDK mismatch, missing SDK, emulator virtualization/device
authorization, dependency-download failure and database migration failure. Never
solve setup by deleting the user's existing project/book.

Disable automatic cloud backup/data extraction for this synthetic financial demo;
P5 implements explicit user-selected versioned export/restore. Explain that uninstall
or device loss destroys unexported local data. No production data is permitted.
A fresh developer record must show exact environment and actual command results.
