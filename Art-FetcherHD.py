import os
import shutil
import requests
import threading
import tkinter as tk
import time
import random
from tkinter import filedialog, scrolledtext, messagebox
import mutagen
from PIL import Image
import io
from mutagen.flac import FLAC, Picture
from mutagen.mp3 import MP3
from mutagen.id3 import ID3, APIC, error
from mutagen.mp4 import MP4, MP4Cover

# ==========================================
# Core Logic Class (Backend)
# ==========================================
class MusicCore:
    def __init__(self, log_func):
        self.log = log_func
        self.AUDIO_EXTENSIONS = ('.mp3', '.flac', '.m4a', '.wav', '.ogg', '.dsf')

    def clean_folder_name(self, name):
        """Cleans illegal characters for Windows/Linux folder naming"""
        invalid_chars = '<>:"/\\|?*'
        for char in invalid_chars:
            name = name.replace(char, '_')
        return name.strip()

    def smart_compress_image(self, img_data, target_size_mb=1.0):
        """
        Three-layer smart compression logic:
        1. Weight check: Return if already under limit.
        2. Quality drop: Try Quality 99 down to 95 at max 3000px.
        3. Resolution drop: Keep Q=95, reduce resolution by 100px increments.
        """
        limit = int(target_size_mb * 1024 * 1024)
        if len(img_data) <= limit:
            return img_data

        try:
            img = Image.open(io.BytesIO(img_data))
            if img.mode != 'RGB':
                img = img.convert('RGB')
            
            orig_w, orig_h = img.size
            current_res = min(orig_w, orig_h, 3000) # Cap at 3000px for embedding
            last_best_data = img_data 

            # Layer 2: Adjust Quality (99 -> 95)
            for q in range(99, 94, -1):
                buf = io.BytesIO()
                temp_img = img.copy()
                temp_img.thumbnail((current_res, current_res), Image.Resampling.LANCZOS)
                temp_img.save(buf, format='JPEG', quality=q)
                last_best_data = buf.getvalue()
                if len(last_best_data) <= limit:
                    return last_best_data

            # Layer 3: Reduce Resolution (Decrement by 100px)
            while current_res > 500:
                current_res -= 100
                buf = io.BytesIO()
                temp_img = img.copy()
                temp_img.thumbnail((current_res, current_res), Image.Resampling.LANCZOS)
                temp_img.save(buf, format='JPEG', quality=95)
                last_best_data = buf.getvalue()
                if len(last_best_data) <= limit:
                    return last_best_data
            
            return last_best_data
        except Exception as e:
            self.log(f"  ⚠️ Smart compression failed: {e}")
            return img_data

    # --- Step 1: Organization ---
    def step1_organize(self, root_folder):
        self.log(f"🚀 Starting organization task (Standardizing paths)...")
        if not os.path.exists(root_folder):
            self.log(f"❌ Path not found: {root_folder}")
            return

        files_to_process = []
        for root, dirs, files in os.walk(root_folder):
            for f in files:
                if f.lower().endswith(self.AUDIO_EXTENSIONS):
                    files_to_process.append(os.path.join(root, f))

        if not files_to_process:
            self.log("  🤷 No music files found.")
            return

        for item_path in files_to_process:
            filename = os.path.basename(item_path)
            try:
                audio = mutagen.File(item_path, easy=True)
                album_name = "Unknown Album"
                artist_name = "Unknown Artist"
                
                if audio:
                    if 'album' in audio and audio['album'][0].strip():
                        album_name = audio['album'][0]
                    elif 'title' in audio and audio['title'][0].strip():
                        album_name = audio['title'][0]
                        
                    if 'albumartist' in audio and audio['albumartist'][0].strip():
                        artist_name = audio['albumartist'][0]
                    elif 'artist' in audio and audio['artist'][0].strip():
                        artist_name = audio['artist'][0]

                target_dir = os.path.join(root_folder, self.clean_folder_name(artist_name), self.clean_folder_name(album_name))
                dest_path = os.path.join(target_dir, filename)

                if item_path == dest_path: continue

                if not os.path.exists(target_dir):
                    os.makedirs(target_dir)
                    self.log(f"  🆕 Directory created: {os.path.basename(target_dir)}")

                if not os.path.exists(dest_path):
                    shutil.move(item_path, dest_path)
                    self.log(f"  🚚 Organized: {filename}")
            except Exception as e:
                self.log(f"  ❌ File processing error {filename}: {e}")
        self.log("✨ Step 1 completed!")

    # --- Step 2: Fetch Covers ---
    def step2_get_covers(self, base_path, country_code="us", mode="skip"):
        self.log(f"🚀 Fetching covers (Mode: {mode}, Region: {country_code.upper()})...")
        for root, _, files in os.walk(base_path):
            save_path = os.path.join(root, "Folder.jpg")
            if mode == "skip" and os.path.exists(save_path): continue

            music_files = [f for f in files if f.lower().endswith(self.AUDIO_EXTENSIONS)]
            if not music_files: continue

            try:
                tag = mutagen.File(os.path.join(root, music_files[0]), easy=True)
                artist_str = tag.get('albumartist', tag.get('artist', ['']))[0]
                album_str = tag.get('album', [''])[0]

                if artist_str and album_str:
                    time.sleep(random.uniform(0.5, 1.2)) # Prevent API ban
                    params = {'term': f"{artist_str} {album_str}", 'entity': 'album', 'limit': 1, 'country': country_code}
                    res = requests.get("https://itunes.apple.com/search", params=params, timeout=10)
                    data = res.json()
                    
                    if data['resultCount'] > 0:
                        base_url = data['results'][0]['artworkUrl100']
                        resolutions = ["9999x9999", "3000x3000", "1400x1400"]
                        for res_str in resolutions:
                            best_url = base_url.replace("100x100bb.jpg", f"{res_str}.jpg")
                            img_res = requests.get(best_url, timeout=15)
                            if img_res.status_code == 200:
                                new_img_data = img_res.content
                                if mode == "compare" and os.path.exists(save_path):
                                    if len(new_img_data) <= os.path.getsize(save_path):
                                        self.log(f"  ⏭️ Existing cover is better/same quality: {os.path.basename(root)}")
                                        break 
                                with open(save_path, 'wb') as f:
                                    f.write(new_img_data)
                                self.log(f"  ✅ Downloaded ({res_str}): {os.path.basename(root)}")
                                break 
            except Exception as e:
                self.log(f"  💥 Download error: {e}")
        self.log("✨ Step 2 completed!")

    # --- Step 3: Embed ---
    def step3_embed(self, base_path):
        self.log(f"🚀 Starting Album-level embedding (Target: < 1MB)...")
        for root, dirs, files in os.walk(base_path):
            cover_path = os.path.join(root, "Folder.jpg")
            if not os.path.exists(cover_path): 
                continue

            audio_files = [f for f in files if f.lower().endswith(('.mp3', '.flac', '.m4a'))]
            if not audio_files: 
                continue

            # Log current album scan
            album_name = os.path.basename(root)
            self.log(f"🔍 Scanning album: {album_name}")

            # 1. Pre-calculate the optimized image for this album (Once per album)
            with open(cover_path, "rb") as f:
                raw_img_data = f.read()
            
            target_img_data = self.smart_compress_image(raw_img_data)
            target_img_size = len(target_img_data)

            # 2. [Sampling] Check only the first song
            first_song_path = os.path.join(root, audio_files[0])
            if self.get_embedded_img_size(first_song_path) == target_img_size:
                # Matches! Skip the entire album folder
                continue

            # 3. If sampling fails, batch update all songs in the folder
            self.log(f"  📦 Changes detected. Updating embedded covers...")
            for f in audio_files:
                f_path = os.path.join(root, f)
                self.embed_to_file(f_path, target_img_data)
                    
        self.log("✨ Step 3 completed!")

    def get_embedded_img_size(self, file_path):
        try:
            audio = mutagen.File(file_path)
            if audio is None: return 0
            if isinstance(audio, FLAC) and audio.pictures: return len(audio.pictures[0].data)
            elif isinstance(audio, MP3):
                for key in audio.keys():
                    if key.startswith('APIC'): return len(audio[key].data)
            elif isinstance(audio, MP4) and audio.tags and 'covr' in audio.tags:
                return len(audio.tags['covr'][0])
        except: pass
        return 0

    def embed_to_file(self, file_path, img_data):
        ext = os.path.splitext(file_path)[1].lower()
        try:
            if ext == '.flac':
                audio = FLAC(file_path)
                pic = Picture(); pic.data = img_data; pic.type = 3; pic.mime = "image/jpeg"
                audio.clear_pictures(); audio.add_picture(pic); audio.save()
            elif ext == '.mp3':
                try: audio = MP3(file_path, ID3=ID3)
                except: audio = MP3(file_path); audio.add_tags()
                audio.tags.delall("APIC")
                audio.tags.add(APIC(encoding=3, mime='image/jpeg', type=3, desc=u'Cover', data=img_data))
                audio.save()
            elif ext == '.m4a':
                audio = MP4(file_path)
                audio.tags['covr'] = [MP4Cover(img_data, imageformat=MP4Cover.FORMAT_JPEG)]
                audio.save()
            return True
        except: return False

# ==========================================
# Frontend Interface (Tkinter)
# ==========================================
class MusicApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Music Manager Tool")
        self.root.geometry("600x600")
        
        self.country_var = tk.StringVar(value="us")
        self.target_path = tk.StringVar()
        self.mode_var = tk.StringVar(value="skip")
        self.s1_var = tk.BooleanVar(value=True)
        self.s2_var = tk.BooleanVar(value=True)
        self.s3_var = tk.BooleanVar(value=True)

        tk.Label(root, text="Music Library Root Folder:").pack(pady=5)
        f_path = tk.Frame(root)
        f_path.pack()
        tk.Entry(f_path, textvariable=self.target_path, width=50).pack(side=tk.LEFT)
        tk.Button(f_path, text="Browse", command=lambda: self.target_path.set(filedialog.askdirectory())).pack(side=tk.LEFT)

        f_opt = tk.LabelFrame(root, text="Actions", padx=10, pady=10)
        f_opt.pack(pady=10, fill="x", padx=20)
        tk.Checkbutton(f_opt, text="1. Organize by Album (Artist Folder > Album Folder)", variable=self.s1_var).pack(anchor="w")
        
        f_s2 = tk.Frame(f_opt)
        f_s2.pack(anchor="w", fill="x")
        tk.Checkbutton(f_s2, text="2. Download Folder.jpg (iTunes)", variable=self.s2_var).pack(side=tk.LEFT)
        tk.Label(f_s2, text="  Mode:").pack(side=tk.LEFT)
        mode_menu = tk.OptionMenu(f_s2, self.mode_var, "skip", "replace", "compare")
        mode_menu.config(width=8)
        mode_menu.pack(side=tk.LEFT)
        mode_menu['menu'].entryconfigure(0, label="Fill (Skip if exists)")
        mode_menu['menu'].entryconfigure(1, label="Clean (Overwrite all)")
        mode_menu['menu'].entryconfigure(2, label="Upgrade (Better quality)")
        
        # Region input for ISO codes
        tk.Label(f_s2, text="  Region(ISO):").pack(side=tk.LEFT)
        self.country_entry = tk.Entry(f_s2, textvariable=self.country_var, width=4, justify='center')
        self.country_entry.pack(side=tk.LEFT, padx=2)
        
        tk.Checkbutton(f_opt, text="3. Size-comparison and Embedding", variable=self.s3_var).pack(anchor="w")

        self.log_box = scrolledtext.ScrolledText(root, height=20)
        self.log_box.pack(pady=10, padx=20, fill="both", expand=True)

        self.btn = tk.Button(root, text="Start Processing", command=self.start, bg="#2e7d32", fg="white", height=2)
        self.btn.pack(pady=10, fill="x", padx=20)

    def start(self):
        if not self.target_path.get(): return
        self.btn.config(state=tk.DISABLED)
        threading.Thread(target=self.work, daemon=True).start()

    def work(self):
        code = self.country_var.get().strip().lower()
        path = self.target_path.get()
        
        core = MusicCore(lambda m: (self.log_box.insert(tk.END, m+"\n"), self.log_box.see(tk.END)))
        if self.s1_var.get(): core.step1_organize(path)
        if self.s2_var.get(): core.step2_get_covers(path, code, self.mode_var.get())
        if self.s3_var.get(): core.step3_embed(path)
        self.log_box.insert(tk.END, "--- All tasks finished ---\n")
        self.btn.config(state=tk.NORMAL)

if __name__ == "__main__":
    root = tk.Tk()
    app = MusicApp(root)
    root.mainloop()