# -*- mode: python ; coding: utf-8 -*-

block_cipher = None

a = Analysis(
    ['voicecontrol.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('templates/*', 'templates'),
        ('C:\\Program Files\\Tesseract-OCR\\tesseract.exe', '.'),
        ('C:\\Program Files\\Tesseract-OCR\\tessdata', 'tessdata'),
    ],
    hiddenimports=[
        'PIL._tkinter_finder',
        'pyttsx3.drivers',
        'pyttsx3.drivers.sapi5',
        'pyautogui',
        'pygame',
        'elevenlabs',
        'cv2',
        'numpy',
        'spacy',
        'spacy.lang.en',
        'pytesseract',
        'thefuzz',
        'mss'
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='VoiceAssistant',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
    disable_windowed_traceback=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='icon.ico'  # Add an icon file if you have one
) 