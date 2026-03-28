# Сборка Arcanum в .exe

## Требования

- Python 3.11 или 3.12 (рекомендуется)
- Windows 10/11 (сборка делается на той же ОС, для которой собирается)

---

## 1. Установка зависимостей

Откройте PowerShell в папке проекта и выполните:

```powershell
pip install -r requirements.txt
pip install pyinstaller
```

---

## 2. Сборка

```powershell
pyinstaller arcanum.spec
```

Процесс займёт 1–3 минуты. После завершения появится папка `dist\Arcanum\`.

---

## 3. Результат

```
dist\
└── Arcanum\
    ├── Arcanum.exe        ← запускаемый файл
    ├── Arcanum_icon.png
    ├── fonts\             ← шрифты (если были скачаны заранее)
    └── ... (библиотеки PyInstaller)
```

> `config.json` создаётся автоматически рядом с `Arcanum.exe` при первом запуске.

---

## 4. Распространение

Передавайте получателю **всю папку** `dist\Arcanum\` целиком (не только `.exe`).  
Можно заархивировать её в `.zip` и отправить.

---

## Советы

### Иконка не отображается?
Конвертируйте `Arcanum_icon.png` в `.ico` и укажите в `arcanum.spec`:
```python
icon="Arcanum_icon.ico"
```
Онлайн-конвертер: https://convertico.com

### Антивирус ругается?
Это нормально для PyInstaller-сборок. Добавьте папку `dist\Arcanum\` в исключения.

### Хочу один файл (.exe без папки)?
В `arcanum.spec` замените блок `EXE` и `COLLECT` на однофайловую сборку:
```python
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,      # добавить
    a.zipfiles,      # добавить
    a.datas,         # добавить
    name="Arcanum",
    console=False,
    icon="Arcanum_icon.png",
    onefile=True,
)
```
И удалите блок `coll = COLLECT(...)`.  
⚠️ Однофайловая сборка запускается медленнее (распаковывает себя во временную папку).

### Уменьшить размер папки?
Установите [UPX](https://upx.github.io/) и добавьте его в PATH — PyInstaller автоматически его использует.
