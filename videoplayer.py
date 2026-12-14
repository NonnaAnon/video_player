import vlc
import tkinter as tk
from tkinter import filedialog
from tkinter import ttk
import sys
import time
import math

class VideoPlayer:
    def __init__(self, root):
        self.root = root
        self.root.title("video player")
        self.root.geometry("1280x720")

        self.instance = vlc.Instance("--play-and-pause --no-audio --aout=directsound")
        self.player = self.instance.media_player_new()
        self.players = []
        self.players.append((self.player, -1))

        self.video_frame = ttk.Frame(self.root)
        self.video_frame.pack(fill=tk.BOTH, expand=True)

        self.controls = ttk.Frame(self.root)
        self.controls.pack(fill=tk.X)

        self.playback_time = tk.DoubleVar()
        self.playback_formatted = tk.StringVar()
        self.volume = tk.DoubleVar()
        self.playback_speed = tk.StringVar()

        # Styles
        self.style = ttk.Style(root)
        self.style.theme_use("clam")

        self.style.configure("TFrame", background="#222")
        self.style.configure("TCheckbutton", background="#222", indicatorbackground="#111", indicatorforeground="#ff1a8b", indicatormargin=2, activebackground="#111")
        self.style.configure("TProgressbar", troughcolor="#111", background="#ff1a8b", borderwidth=0)
        self.style.configure("TScale", troughcolor="#111", sliderlength=20)
        self.style.configure("TLabel", foreground="#eee", background="#222")
        self.style.configure("TButton", foreground="#eee", background="#333", relief="flat")

        self.style.map("TButton", background=[("pressed", "#111111"), ("active","#444444")])



        self.tracks_select = []
        self.tracks_bool = []

        self.playback = ttk.Progressbar(self.controls, maximum=1, orient="horizontal", variable=self.playback_time)
        self.playback.pack(side=tk.TOP, fill=tk.X)

        ttk.Button(self.controls, text="Open File", takefocus=0, command=self.file_dialog).pack(side=tk.LEFT)
        ttk.Button(self.controls, text="Play", takefocus=0, command=self.pause).pack(side=tk.LEFT)

        ttk.Label(self.controls, textvariable=self.playback_formatted, padding=5, width=8, anchor="center").pack(side=tk.LEFT)
        self.playback_formatted.set("0:00")

        ttk.Label(self.controls, text="Volume", padding=5).pack(side=tk.LEFT)
        vol_slider = ttk.Scale(self.controls, to=200, orient="horizontal", takefocus=0, variable=self.volume, command=self.volume_change)
        vol_slider.pack(side=tk.LEFT)
        vol_slider.set(100)

        ttk.Label(self.controls, text="Speed", padding=5).pack(side=tk.LEFT)
        self.speed_entry = ttk.Entry(self.controls, textvariable=self.playback_speed, width=4, justify="center")
        self.speed_entry.pack(side=tk.LEFT)
        self.playback_speed.set("1")

        self.tracks_frame = ttk.Frame(self.controls)
        self.tracks_frame.pack(side=tk.LEFT)
        ttk.Label(self.tracks_frame, text="Audio Tracks", padding=5).pack(side=tk.LEFT)

        self.root.bind("<F12>", self.fullscreen)
        self.playback.bind("<ButtonPress-1>", self.playback_jump)
        self.playback.bind("<B1-Motion>", self.playback_jump)
        self.speed_entry.bind("<FocusOut>", self.speed_change)
        self.root.bind("<ButtonPress-1>", lambda e: self.root.focus_set() if e.widget is not self.speed_entry else None)
        self.root.bind("<space>", self.space)
        self.root.bind("<Left>", self.frame_back)
        self.root.bind("<Right>", self.frame_forward)

        self.last_check_time = 0
        self.time_since_last = 0


    def file_dialog(self):
        filepath = filedialog.askopenfilename(filetypes=[("Video Files", "*.mp4 *.mkv *.avi *.mov"), ("All Files", "*.*")])
        if not filepath:
            return
        self.open_file(filepath)

    def open_file(self, filepath):
        for player, track in self.players:
            if track != -1:
                player.release()
        self.players.clear()

        for track in self.tracks_select:
            track.destroy()
        self.tracks_select.clear()

        self.tracks_bool.clear()

        self.players.append((self.player, -1))


        media = self.instance.media_new(filepath)
        media.parse()
        self.player.set_media(media)

        window_id = self.video_frame.winfo_id()
        self.player.set_hwnd(window_id)

        self.playback.configure(maximum=media.get_duration())

        self.list_tracks(media)

        for player, track in self.players:
            player.play()

        # wait for all tracks to initialise
        timer = 0
        while timer < 5:
            for player, track in self.players:
                if player.get_state() != vlc.State.Playing:
                    break
            else:
                timer = 5
            timer += 0.1
            time.sleep(0.1)

        for player, track in self.players:
            player.audio_set_track(track + 1)
            player.set_time(0)

    def list_tracks(self, media):
        tracks = media.tracks_get()
        audio_tracks = []
        for track in tracks:
            if track.type == vlc.TrackType.audio:
                audio_tracks.append(track)

        for track in range(len(audio_tracks)):

            track_var = tk.BooleanVar(value=True)
            track_select = ttk.Checkbutton(self.tracks_frame, variable=track_var, command=self.audio_track_selection, state="1", takefocus=0)
            track_select.pack(side=tk.LEFT)
            self.tracks_select.append(track_select)
            self.tracks_bool.append(track_var)

            audio_instance = vlc.Instance("--play-and-pause --no-video --aout=directsound")
            audio_player = audio_instance.media_player_new()
            audio_player.set_media(media)
            self.players.append((audio_player, track))


    def frame_back(self, event):
        current_frame = self.player.get_time()
        jump_ms = int(1000.0/self.player.get_fps())
        for player, track in self.players:
            player.set_time(current_frame - jump_ms)

    def frame_forward(self, event):
        current_frame = self.player.get_time()
        jump_ms = int(1000.0/self.player.get_fps())
        for player, track in self.players:
            player.set_time(current_frame + jump_ms)

    def pause(self):
        if self.player.get_state() == vlc.State.Playing:
            for player, track in self.players:
                player.set_pause(1)
        else:
            for player, track in self.players:
                player.play()
                player.set_pause(0)
        
    def space(self, event):
        self.pause()

    def fullscreen(self, event):
        fullscreen = self.root.attributes("-fullscreen")

        if fullscreen:
            self.root.attributes("-fullscreen", False)
            self.controls.pack(fill=tk.X)
        else:
            self.root.attributes("-fullscreen", True)
            self.controls.pack_forget()

    def playback_update(self):
        self.current_check_time = self.player.get_time()
        jump_ms = int(1000.0/max(self.player.get_fps(), 1))

        if self.last_check_time == self.current_check_time:
            if self.player.is_playing() == 1:
                self.time_since_last += jump_ms * self.player.get_rate()
            current_time = self.current_check_time + self.time_since_last
        else:
            current_time = self.current_check_time
            self.time_since_last = 0
            self.last_check_time = self.current_check_time

        self.playback_time.set(current_time)

        seconds = math.floor(current_time / 1000)
        minutes = math.floor(seconds/60)
        seconds -= minutes * 60
        mm = str(minutes)
        ss = str(seconds)
        if len(mm) < 2:
            mm = "0"+mm
        if len(ss) < 2:
            ss = "0"+ss

        self.playback_formatted.set(f"{mm}:{ss}")
        
        root.after(jump_ms, self.playback_update)

    def playback_jump(self, event):
        width = self.playback.winfo_width()
        val = (event.x/width) * self.playback["maximum"]
        for player, track in self.players:
            player.set_time(int(float(val)))

    def volume_change(self, val):
        self.volume = val
        self.audio_track_selection()

    def speed_change(self, event):
        self.speed_entry.selection_clear()
        for player, track in self.players:
            player.set_rate(float(self.playback_speed.get()))


    def audio_track_selection(self):
        for track in range(len(self.tracks_bool)):
            if self.tracks_bool[track].get() == True:
                self.players[track + 1][0].audio_set_volume(int(float(self.volume)))
            else:
                self.players[track + 1][0].audio_set_volume(0)



if __name__ == "__main__":
    root = tk.Tk()
    app = VideoPlayer(root)

    app.playback_update()

    path = None
    if len(sys.argv) >= 2:
        path = sys.argv[1]
        app.open_file(path)

    root.mainloop()