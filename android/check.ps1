$ErrorActionPreference="Stop"
$jdk="$env:JAVA_HOME/bin"
New-Item -ItemType Directory -Force android/out/test | Out-Null
& "$jdk/javac.exe" -encoding UTF-8 --release 8 -cp android/tools/desktop.jar -d android/out/test android/src/Yuv.java android/src/Timing.java android/src/Commands.java android/src/Vision.java android/tests/Check.java
if ($LASTEXITCODE) {throw "compile failed"}
& "$jdk/java.exe" "-Dfile.encoding=UTF-8" -cp "android/tools/desktop.jar;android/out/test" org.nirvor.assist.Check
if ($LASTEXITCODE) {throw "checks failed"}

