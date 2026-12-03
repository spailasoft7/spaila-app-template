import json

MANIFEST = 'app/src/main/AndroidManifest.xml'
MAIN = 'app/src/main/java/com/spaila/webview/MainActivity.java'
JS = 'app/src/main/assets/www/spaila.js'
CONFIG = 'app/src/main/assets/www/app-config.json'

with open(MANIFEST, encoding='utf-8') as f: manifest = f.read()
with open(MAIN, encoding='utf-8') as f: main = f.read()
with open(JS, encoding='utf-8') as f: js = f.read()
with open(CONFIG, encoding='utf-8') as f: cfg = json.load(f)

# 1. Permissions
perms = '''    <uses-permission android:name="android.permission.CAMERA" />
    <uses-permission android:name="android.permission.RECORD_AUDIO" />
    <uses-permission android:name="android.permission.ACCESS_FINE_LOCATION" />
    <uses-permission android:name="android.permission.ACCESS_COARSE_LOCATION" />
'''
if 'android.permission.CAMERA' not in manifest:
    manifest = manifest.replace(
        '<uses-permission android:name="android.permission.USE_BIOMETRIC" />',
        '<uses-permission android:name="android.permission.USE_BIOMETRIC" />\n' + perms
    )
    with open(MANIFEST, 'w', encoding='utf-8') as f: f.write(manifest)
    print('1. Manifest permissions added.')

# 2. Config
cfg['features']['camera'] = True
cfg['features']['mic'] = True
cfg['features']['location'] = True
cfg['features']['files'] = True
cfg['features']['sensors'] = True
with open(CONFIG, 'w', encoding='utf-8') as f: json.dump(cfg, f, indent=2)
print('2. app-config.json flags added.')

# 3. Imports
imports = '''import android.hardware.Sensor;
import android.hardware.SensorEvent;
import android.hardware.SensorEventListener;
import android.hardware.SensorManager;
import android.location.Location;
import android.location.LocationManager;
import android.media.MediaRecorder;
import android.os.Environment;
import android.provider.MediaStore;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.util.Base64;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileOutputStream;
'''
if 'android.hardware.SensorManager' not in main:
    main = main.replace('import android.speech.tts.TextToSpeech;', imports + 'import android.speech.tts.TextToSpeech;')

# 4. Fields
fields = '''    private int pendingCameraCallId = -1;
    private int pendingPhotoPickerCallId = -1;
    private int pendingLocationCallId = -1;
    private MediaRecorder audioRecorder;
    private File audioRecordFile;
    private SensorManager sensorManager;
    private float[] lastSensorValues = new float[3];
'''
if 'pendingCameraCallId' not in main:
    main = main.replace(
        'private int pendingSpeechCallId = -1;',
        'private int pendingSpeechCallId = -1;\n' + fields
    )

# 5. Sensor init in onCreate
if 'initSensors();' not in main:
    main = main.replace(
        'setupSpailaBridge();',
        'setupSpailaBridge();\n        initSensors();'
    )

# 6. Cases in handleMessage
new_cases = '''            } else if (fn.equals("takePhoto")) {
                takePhoto(callId);

            } else if (fn.equals("pickPhoto")) {
                pickPhoto(callId);

            } else if (fn.equals("startRecordingAudio")) {
                startRecordingAudio(callId);

            } else if (fn.equals("stopRecordingAudio")) {
                stopRecordingAudio(callId);

            } else if (fn.equals("getLocation")) {
                getDeviceLocation(callId);

            } else if (fn.equals("saveFile")) {
                saveFileToDownloads(callId, args.getString(0), args.getString(1));

            } else if (fn.equals("getSensorData")) {
                getSensorData(callId);
'''
if 'fn.equals("takePhoto")' not in main:
    main = main.replace(
        '            } else if (fn.equals("startSpeechRecognition")) {',
        new_cases + '            } else if (fn.equals("startSpeechRecognition")) {'
    )

# 7. Methods
methods = '''
    private void initSensors() {
        try {
            sensorManager = (SensorManager) getSystemService(Context.SENSOR_SERVICE);
            if (sensorManager != null) {
                Sensor accel = sensorManager.getDefaultSensor(Sensor.TYPE_ACCELEROMETER);
                if (accel != null) {
                    sensorManager.registerListener(new SensorEventListener() {
                        @Override
                        public void onSensorChanged(SensorEvent event) {
                            lastSensorValues[0] = event.values[0];
                            lastSensorValues[1] = event.values[1];
                            lastSensorValues[2] = event.values[2];
                        }
                        @Override
                        public void onAccuracyChanged(Sensor sensor, int accuracy) {}
                    }, accel, SensorManager.SENSOR_DELAY_NORMAL);
                }
            }
        } catch (Exception ignored) {}
    }

    private void takePhoto(int callId) {
        if (checkSelfPermission(android.Manifest.permission.CAMERA) != android.content.pm.PackageManager.PERMISSION_GRANTED) {
            requestPermissions(new String[]{android.Manifest.permission.CAMERA}, 3001);
            pendingCameraCallId = callId;
            return;
        }
        pendingCameraCallId = callId;
        Intent intent = new Intent(MediaStore.ACTION_IMAGE_CAPTURE);
        startActivityForResult(intent, 3001);
    }

    private void pickPhoto(int callId) {
        pendingPhotoPickerCallId = callId;
        Intent intent = new Intent(Intent.ACTION_PICK, MediaStore.Images.Media.EXTERNAL_CONTENT_URI);
        startActivityForResult(intent, 3002);
    }

    private void startRecordingAudio(int callId) {
        if (checkSelfPermission(android.Manifest.permission.RECORD_AUDIO) != android.content.pm.PackageManager.PERMISSION_GRANTED) {
            requestPermissions(new String[]{android.Manifest.permission.RECORD_AUDIO}, 3003);
            replyError(callId, "Microphone permission requested. Tap again once granted.");
            return;
        }
        try {
            audioRecordFile = new File(getCacheDir(), "spaila_audio.mp4");
            audioRecorder = new MediaRecorder();
            audioRecorder.setAudioSource(MediaRecorder.AudioSource.MIC);
            audioRecorder.setOutputFormat(MediaRecorder.OutputFormat.MPEG_4);
            audioRecorder.setAudioEncoder(MediaRecorder.AudioEncoder.AAC);
            audioRecorder.setOutputFile(audioRecordFile.getAbsolutePath());
            audioRecorder.prepare();
            audioRecorder.start();
            reply(callId, "true");
        } catch (Exception e) {
            replyError(callId, "Record error: " + e.getMessage());
        }
    }

    private void stopRecordingAudio(int callId) {
        try {
            if (audioRecorder != null) {
                audioRecorder.stop();
                audioRecorder.release();
                audioRecorder = null;
                reply(callId, JSONObject.quote(audioRecordFile != null ? audioRecordFile.getAbsolutePath() : ""));
            } else {
                replyError(callId, "No active recording");
            }
        } catch (Exception e) {
            replyError(callId, "Stop error: " + e.getMessage());
        }
    }

    private void getDeviceLocation(int callId) {
        if (checkSelfPermission(android.Manifest.permission.ACCESS_FINE_LOCATION) != android.content.pm.PackageManager.PERMISSION_GRANTED) {
            requestPermissions(new String[]{android.Manifest.permission.ACCESS_FINE_LOCATION, android.Manifest.permission.ACCESS_COARSE_LOCATION}, 3004);
            pendingLocationCallId = callId;
            return;
        }
        try {
            LocationManager lm = (LocationManager) getSystemService(Context.LOCATION_SERVICE);
            Location loc = null;
            if (lm != null) {
                loc = lm.getLastKnownLocation(LocationManager.GPS_PROVIDER);
                if (loc == null) loc = lm.getLastKnownLocation(LocationManager.NETWORK_PROVIDER);
            }
            if (loc != null) {
                JSONObject res = new JSONObject();
                res.put("latitude", loc.getLatitude());
                res.put("longitude", loc.getLongitude());
                res.put("accuracy", loc.getAccuracy());
                res.put("provider", loc.getProvider());
                reply(callId, res.toString());
            } else {
                replyError(callId, "Location currently unavailable");
            }
        } catch (Exception e) {
            replyError(callId, "Location error: " + e.getMessage());
        }
    }

    private void saveFileToDownloads(int callId, String filename, String content) {
        try {
            File downloads = Environment.getExternalStoragePublicDirectory(Environment.DIRECTORY_DOWNLOADS);
            File dest = new File(downloads, filename);
            try (FileOutputStream fos = new FileOutputStream(dest)) {
                fos.write(content.getBytes("UTF-8"));
            }
            NotificationHelper.show(this, "File Saved", filename + " saved to Downloads");
            reply(callId, JSONObject.quote(dest.getAbsolutePath()));
        } catch (Exception e) {
            replyError(callId, "Save error: " + e.getMessage());
        }
    }

    private void getSensorData(int callId) {
        try {
            JSONObject res = new JSONObject();
            res.put("x", (double) lastSensorValues[0]);
            res.put("y", (double) lastSensorValues[1]);
            res.put("z", (double) lastSensorValues[2]);
            reply(callId, res.toString());
        } catch (Exception e) {
            replyError(callId, "Sensor error: " + e.getMessage());
        }
    }
'''
if 'private void initSensors()' not in main:
    main = main.replace(
        '    private void authenticateBiometric(int callId, String promptText) {',
        methods + '\n    private void authenticateBiometric(int callId, String promptText) {'
    )

# 8. Activity Result Handlers
activity_results = '''        if (requestCode == 3001 && pendingCameraCallId != -1) {
            if (resultCode == RESULT_OK && data != null && data.getExtras() != null) {
                Bitmap bmp = (Bitmap) data.getExtras().get("data");
                if (bmp != null) {
                    ByteArrayOutputStream stream = new ByteArrayOutputStream();
                    bmp.compress(Bitmap.CompressFormat.JPEG, 85, stream);
                    String b64 = Base64.encodeToString(stream.toByteArray(), Base64.NO_WRAP);
                    reply(pendingCameraCallId, JSONObject.quote("data:image/jpeg;base64," + b64));
                } else {
                    replyError(pendingCameraCallId, "No photo captured");
                }
            } else {
                replyError(pendingCameraCallId, "Camera cancelled");
            }
            pendingCameraCallId = -1;
        }
        if (requestCode == 3002 && pendingPhotoPickerCallId != -1) {
            if (resultCode == RESULT_OK && data != null && data.getData() != null) {
                try {
                    java.io.InputStream is = getContentResolver().openInputStream(data.getData());
                    Bitmap bmp = BitmapFactory.decodeStream(is);
                    ByteArrayOutputStream stream = new ByteArrayOutputStream();
                    bmp.compress(Bitmap.CompressFormat.JPEG, 85, stream);
                    String b64 = Base64.encodeToString(stream.toByteArray(), Base64.NO_WRAP);
                    reply(pendingPhotoPickerCallId, JSONObject.quote("data:image/jpeg;base64," + b64));
                } catch (Exception e) {
                    replyError(pendingPhotoPickerCallId, "Photo read error: " + e.getMessage());
                }
            } else {
                replyError(pendingPhotoPickerCallId, "Photo pick cancelled");
            }
            pendingPhotoPickerCallId = -1;
        }
'''
if 'requestCode == 3001' not in main:
    main = main.replace(
        '        if (requestCode == 2002 && pendingSpeechCallId != -1) {',
        activity_results + '        if (requestCode == 2002 && pendingSpeechCallId != -1) {'
    )

with open(MAIN, 'w', encoding='utf-8') as f: f.write(main)
print('3. MainActivity.java updated.')

# 9. Bridge methods in spaila.js
js_additions = '''    // Captures a photo using phone camera and returns base64 data URL
    takePhoto: function () {
      return sendAndWait("takePhoto", []);
    },
    // Picks a photo from gallery and returns base64 data URL
    pickPhoto: function () {
      return sendAndWait("pickPhoto", []);
    },
    // Starts microphone audio recording
    startRecordingAudio: function () {
      return sendAndWait("startRecordingAudio", []);
    },
    // Stops microphone audio recording and returns file path
    stopRecordingAudio: function () {
      return sendAndWait("stopRecordingAudio", []);
    },
    // Gets GPS location: Promise<{ latitude, longitude, accuracy, provider }>
    getLocation: function () {
      return sendAndWait("getLocation", []);
    },
    // Saves a file into public Downloads
    saveFile: function (filename, content) {
      return sendAndWait("saveFile", [String(filename || "note.txt"), String(content || "")]);
    },
    // Gets accelerometer data: Promise<{ x, y, z }>
    getSensorData: function () {
      return sendAndWait("getSensorData", []);
    },
'''
if 'takePhoto: function' not in js:
    js = js.replace(
        '    // Authenticates using Fingerprint, Face, or Phone PIN.',
        js_additions + '    // Authenticates using Fingerprint, Face, or Phone PIN.'
    )
    with open(JS, 'w', encoding='utf-8') as f: f.write(js)
    print('4. spaila.js updated.')

print('Done!')
