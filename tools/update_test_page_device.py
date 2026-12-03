TESTS = 'app/src/main/assets/www/features-test.html'

with open(TESTS, encoding='utf-8') as f:
    tests = f.read()

device_section = '''  <!-- 10. HARDWARE, MEDIA & SENSORS -->
  <div class="section">
    <div class="section-title">📷 Camera, Mic, GPS & Sensors</div>
    <button class="green" onclick="Spaila.takePhoto().then(function(img){ document.getElementById('photoPreview').src = img; document.getElementById('photoPreview').style.display='block'; Spaila.toast('Photo captured!'); }).catch(function(e){ Spaila.toast('Err: ' + e.message); })">Take Photo (Camera)</button>
    <button onclick="Spaila.pickPhoto().then(function(img){ document.getElementById('photoPreview').src = img; document.getElementById('photoPreview').style.display='block'; Spaila.toast('Photo selected!'); }).catch(function(e){ Spaila.toast('Err: ' + e.message); })">Pick Photo from Gallery</button>
    <img id="photoPreview" style="display:none; width:100%; border-radius:8px; margin:8px 0;" alt="Preview" />

    <button onclick="Spaila.startRecordingAudio().then(function(){ Spaila.toast('Recording audio... Speak now!'); }).catch(function(e){ Spaila.toast('Err: ' + e.message); })">Start Recording Audio (Mic)</button>
    <button class="amber" onclick="Spaila.stopRecordingAudio().then(function(path){ alert('Recording saved at:\\n' + path); }).catch(function(e){ Spaila.toast('Err: ' + e.message); })">Stop Recording Audio</button>

    <button onclick="Spaila.getLocation().then(function(loc){ alert('GPS Location:\\nLat: ' + loc.latitude + '\\nLon: ' + loc.longitude + '\\nAccuracy: ' + loc.accuracy + 'm'); }).catch(function(e){ Spaila.toast('Err: ' + e.message); })">Get GPS Location</button>
    <button onclick="Spaila.getSensorData().then(function(s){ alert('Accelerometer:\\nX: ' + s.x.toFixed(2) + '\\nY: ' + s.y.toFixed(2) + '\\nZ: ' + s.z.toFixed(2)); }).catch(function(e){ Spaila.toast('Err: ' + e.message); })">Read Accelerometer Sensor</button>
    <button onclick="Spaila.saveFile('my_spaila_note.txt', 'Hello from Spaila app! Saved on ' + new Date().toString()).then(function(path){ alert('Saved to:\\n' + path); }).catch(function(e){ Spaila.toast('Err: ' + e.message); })">Save Text File to Downloads</button>
  </div>
'''

if '10. HARDWARE, MEDIA & SENSORS' not in tests:
    tests = tests.replace('  <!-- 9. SECURITY & VOICE INPUT -->', device_section + '\n  <!-- 9. SECURITY & VOICE INPUT -->')
    with open(TESTS, 'w', encoding='utf-8') as f:
        f.write(tests)
    print('features-test.html updated with Camera, Mic, GPS, Files, and Sensors!')
else:
    print('Test page already updated.')
