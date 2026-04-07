# iTuneArt-Fetcher-HD

A high-performance Python tool to organize music libraries, fetch high-definition covers from iTunes, and embed them with **Smart Compression**.

---

## ⚠️ Important: Metadata Requirement
This tool relies heavily on file metadata (ID3 tags, FLAC tags, etc.). **Please ensure your music files have accurate "Artist" and "Album" tags before running.** We strongly recommend using **MusicBrainz Picard** or other metadata editors to clean up your tags first for the best results.

---

## 🌟 Key Features

* **📂 Auto-Organization:** Standardizes your library into an `Artist / Album / Tracks` structure based on your file tags.
* **🔍 Global iTunes Integration:** Fetches high-res covers (up to 9999x9999) from any iTunes region (US, JP, TW, SE, etc.) using ISO codes.
* **💎 Smart 3-Layer Compression:** Maintains a safe embedding limit of **1MB** per file for maximum compatibility with mobile players and car head units.
    * **The Logic:** It dynamically adjusts Image Quality (99-95) and Resolution (capping at 3000px) to find the "Sweet Spot"—the highest possible quality within the 1MB limit.
* **⚡ Lightning-Fast Scanning:** Uses an **Album-Level Sampling** strategy. The script checks only the first track of an album; if it matches the target optimized cover size, the entire folder is skipped. This reduces processing time by over 90% for large libraries.

---

## 🛠️ Requirements

Before running the script, make sure you have **Python 3.6 or higher** installed.

Then, install the necessary dependencies by running this command in your terminal or command prompt:

```bash
pip install mutagen Pillow requests
```

---

## 🚀 How to Use

1. **Run the script:**
   ```bash
   python music_manager.py
   ```
2. **Select Root Folder:** Choose your music library directory.
3. **Configure Actions:**
   * **Step 1:** Organize files into clean folders based on tags.
   * **Step 2:** Download `Folder.jpg` from iTunes (Choose your region and download mode).
   * **Step 3:** Perform smart embedding into audio files.
4. **Click Start:** Monitor the real-time progress in the log box.

---

## 💡 The "Smart Embed" Logic
This tool is designed with a "Folder-First" philosophy:
1. **External Preservation:** Your original high-res `Folder.jpg` is kept untouched in the directory.
2. **Internal Optimization:** A smart-compressed version is generated in memory and embedded into the audio tags.
3. **Efficiency:** By comparing **exact Byte sizes**, the script knows instantly if a file was already processed, preventing redundant disk writes.

---

## 📝 License
MIT License - Feel free to use and modify!
