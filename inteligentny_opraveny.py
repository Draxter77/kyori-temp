#!/usr/bin/env python3
"""
INTELIGENTNÝ PROGRAMÁTOR - JEDNODUCHŠIA VERZIA
"""

from flask import Flask, render_template_string, jsonify, request, send_file
import subprocess
import threading
import os
import shutil
from pathlib import Path
import datetime
import requests
import time

app = Flask(__name__)

BASE_DIR = Path.home() / "AndroidAI"
APK_DIR = BASE_DIR / "apk_hotove"
PROJECTS_DIR = BASE_DIR / "projekty"
LOG_DIR = BASE_DIR / "logy"

for dir in [APK_DIR, PROJECTS_DIR, LOG_DIR]:
    dir.mkdir(exist_ok=True)

class Programmer:
    def __init__(self):
        self.sdk = Path.home() / "Android/Sdk"
        self.status = "ready"
        self.logs = []
        self.attempt = 0
        
    def check_ollama(self):
        try:
            r = requests.get("http://localhost:11434/api/tags", timeout=2)
            if r.status_code == 200:
                models = r.json().get("models", [])
                return {"status": "online", "models": [m["name"] for m in models]}
        except:
            pass
        return {"status": "offline", "models": []}
    
    def generate(self, name, prompt, model):
        self.status = "running"
        self.logs = [f"🎯 Spúšťam: {name}"]
        self.attempt = 0
        
        def run():
            try:
                proj = PROJECTS_DIR / name
                if proj.exists(): shutil.rmtree(proj)
                
                # Zakladna struktura
                (proj / "app/src/main/java/com/example" / name).mkdir(parents=True)
                (proj / "gradle/wrapper").mkdir(parents=True)
                
                # Gradle wrapper
                os.system(f"cd {proj}/gradle/wrapper && curl -L -O https://github.com/gradle/gradle/raw/master/gradle/wrapper/gradle-wrapper.jar 2>/dev/null")
                
                with open(proj / "gradle/wrapper/gradle-wrapper.properties", 'w') as f:
                    f.write("distributionBase=GRADLE_USER_HOME\ndistributionPath=wrapper/dists\ndistributionUrl=https\\://services.gradle.org/distributions/gradle-8.4-bin.zip\nzipStoreBase=GRADLE_USER_HOME\nzipStorePath=wrapper/dists")
                
                with open(proj / "gradlew", 'w') as f:
                    f.write("#!/bin/sh\nDIR=\"$(cd \"$(dirname \"$0\")\" && pwd)\"\nJAR=\"$DIR/gradle/wrapper/gradle-wrapper.jar\"\nexec java -Xmx512m -jar \"$JAR\" \"$@\"")
                os.chmod(proj / "gradlew", 0o755)
                
                # Manifest
                with open(proj / "app/src/main/AndroidManifest.xml", 'w') as f:
                    f.write(f'''<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android">
    <application android:label="{name}" android:theme="@style/Theme.AppCompat.Light">
        <activity android:name=".MainActivity" android:exported="true">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
        </activity>
    </application>
</manifest>''')
                
                # MainActivity
                java_code = f'''package com.example.{name};

import android.os.Bundle;
import android.widget.TextView;
import androidx.appcompat.app.AppCompatActivity;

public class MainActivity extends AppCompatActivity {{
    @Override
    protected void onCreate(Bundle savedInstanceState) {{
        super.onCreate(savedInstanceState);
        
        TextView tv = new TextView(this);
        tv.setTextSize(24);
        tv.setPadding(50, 50, 50, 50);
        tv.setText("Ahoj z {name}!");
        
        setContentView(tv);
    }}
}}'''
                
                with open(proj / f"app/src/main/java/com/example/{name}/MainActivity.java", 'w') as f:
                    f.write(java_code)
                
                # Gradle files
                with open(proj / "settings.gradle", 'w') as f:
                    f.write(f'''pluginManagement {{
    repositories {{
        google()
        mavenCentral()
        gradlePluginPortal()
    }}
}}
dependencyResolutionManagement {{
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {{
        google()
        mavenCentral()
    }}
}}
rootProject.name = "{name}"
include ':app' ''')
                
                with open(proj / "build.gradle", 'w') as f:
                    f.write("plugins { id 'com.android.application' version '8.1.0' apply false }")
                
                with open(proj / "app/build.gradle", 'w') as f:
                    f.write(f'''plugins {{
    id 'com.android.application'
}}
android {{
    namespace 'com.example.{name}'
    compileSdk 33
    defaultConfig {{
        applicationId "com.example.{name}"
        minSdk 21
        targetSdk 33
        versionCode 1
        versionName "1.0"
    }}
}}
dependencies {{
    implementation 'androidx.appcompat:appcompat:1.6.1'
}}''')
                
                with open(proj / "gradle.properties", 'w') as f:
                    f.write("org.gradle.jvmargs=-Xmx2048m\nandroid.useAndroidX=true")
                
                with open(proj / "local.properties", 'w') as f:
                    f.write(f"sdk.dir={self.sdk}")
                
                self.logs.append("🔨 Buildujem...")
                
                # Build
                proc = subprocess.Popen(
                    [str(proj/"gradlew"), "assembleDebug"],
                    cwd=str(proj),
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True
                )
                
                output, _ = proc.communicate()
                
                if proc.returncode == 0:
                    apk = proj / "app/build/outputs/apk/debug/app-debug.apk"
                    if apk.exists():
                        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
                        new_name = f"{name}_{timestamp}.apk"
                        shutil.copy(apk, APK_DIR / new_name)
                        self.logs.append(f"✅ APK: {new_name}")
                        self.status = "success"
                    else:
                        self.logs.append("❌ APK neexistuje")
                        self.status = "error"
                else:
                    self.logs.append("❌ Build zlyhal")
                    self.status = "error"
                    
            except Exception as e:
                self.logs.append(f"❌ Chyba: {str(e)}")
                self.status = "error"
        
        threading.Thread(target=run).start()
        return True

p = Programmer()

@app.route('/')
def index():
    ollama = p.check_ollama()
    return render_template_string('''
    <!DOCTYPE html>
    <html>
    <head>
        <title>🤖 Programátor Legion 9</title>
        <style>
            body { font-family: Arial; background: #1a1a1a; color: white; padding: 20px; }
            .container { max-width: 1200px; margin: 0 auto; }
            h1 { color: #4CAF50; }
            .panel { background: #333; padding: 20px; border-radius: 10px; margin-bottom: 20px; }
            input, textarea, select { width: 100%; padding: 10px; margin: 10px 0; background: #444; color: white; border: 1px solid #555; border-radius: 5px; }
            button { background: #4CAF50; color: white; padding: 15px; border: none; width: 100%; font-size: 18px; border-radius: 5px; cursor: pointer; }
            .log { background: #000; padding: 10px; height: 300px; overflow-y: auto; font-family: monospace; border-radius: 5px; }
            .log-line { color: #00ff00; margin: 2px 0; }
            .badge { display: inline-block; padding: 5px 10px; border-radius: 5px; margin: 5px; }
            .online { background: #4CAF50; }
            .offline { background: #f44336; }
            .running { background: #ff9800; }
            .apk-item { background: #444; padding: 10px; margin: 5px 0; display: flex; justify-content: space-between; border-radius: 5px; }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>🤖 Automatický programátor - Legion 9</h1>
            
            <div class="panel">
                <span class="badge {{ 'online' if ollama.status == 'online' else 'offline' }}">Ollama: {{ ollama.status }}</span>
                <span class="badge" id="status-badge">Pripravený</span>
                <span class="badge" id="attempt-badge">Pokus: 0</span>
            </div>
            
            <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 20px;">
                <div class="panel">
                    <h3>🎯 Nová aplikácia</h3>
                    <input type="text" id="name" placeholder="Názov" value="videoapp">
                    <textarea id="prompt" rows="5">vytvor generator videa z jpg a textu</textarea>
                    <select id="model">
                        {% for m in ollama.models %}
                        <option>{{ m }}</option>
                        {% endfor %}
                    </select>
                    <button onclick="start()">🚀 GENERUJ</button>
                </div>
                
                <div class="panel">
                    <h3>📋 Výstup</h3>
                    <div class="log" id="log"></div>
                </div>
            </div>
            
            <div class="panel">
                <h3>📁 Hotové APK</h3>
                <div id="apks"></div>
            </div>
        </div>
        
        <script>
            function load() {
                fetch('/api/status').then(r=>r.json()).then(d=>{
                    document.getElementById('status-badge').innerText = d.status;
                    document.getElementById('attempt-badge').innerText = 'Pokus: ' + d.attempt;
                    
                    let logHtml = '';
                    d.logs.forEach(l => {
                        let color = l.includes('❌') ? '#ff4444' : (l.includes('⚠️') ? '#ffaa00' : '#00ff00');
                        logHtml += '<div class="log-line" style="color:' + color + '">' + l + '</div>';
                    });
                    document.getElementById('log').innerHTML = logHtml;
                    
                    let apkHtml = '';
                    d.apks.forEach(a => {
                        apkHtml += '<div class="apk-item">' + a.name + ' (' + a.size + ') <a href="/api/download/' + a.name + '" style="color:#4CAF50">📥</a></div>';
                    });
                    document.getElementById('apks').innerHTML = apkHtml || '<div>Žiadne APK</div>';
                });
            }
            
            function start() {
                fetch('/api/generate', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({
                        name: document.getElementById('name').value,
                        prompt: document.getElementById('prompt').value,
                        model: document.getElementById('model').value
                    })
                });
            }
            
            setInterval(load, 1000);
            load();
        </script>
    </body>
    </html>
    ''', ollama=ollama)

@app.route('/api/status')
def status():
    apks = []
    for apk in sorted(APK_DIR.glob("*.apk"), key=lambda x: x.stat().st_ctime, reverse=True)[:20]:
        apks.append({
            "name": apk.name,
            "size": f"{apk.stat().st_size/1024/1024:.1f}MB"
        })
    return jsonify({
        "status": p.status,
        "logs": p.logs[-50:],
        "attempt": p.attempt,
        "apks": apks
    })

@app.route('/api/generate', methods=['POST'])
def generate():
    data = request.json
    p.generate(data['name'], data['prompt'], data['model'])
    return jsonify({"ok": True})

@app.route('/api/download/<name>')
def download(name):
    return send_file(APK_DIR/name, as_attachment=True)

if __name__ == '__main__':
    print("="*50)
    print("🤖 PROGRAMÁTOR PRE LEGION 9")
    print("="*50)
    print("📱 Otvor: http://localhost:5000")
    print("="*50)
    app.run(host='0.0.0.0', port=5000, debug=True)
