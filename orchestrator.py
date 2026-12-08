import queue
import threading
import logging
import youtube_dl
import download

logger = logging.getLogger("orchestrator")


class VariableHook:
    def __init__(self):
        self.hook = self.hookwarning

    def hookwarning(self, d):
        logger.warning("Called unregistered hook!")

    def set_hook(self, h):
        self.hook = h

    def forward_hook(self, d):
        self.hook(d)


class SilentLogger(object):
    def debug(self, msg):
        pass

    def warning(self, msg):
        pass

    def error(self, msg):
        logger.error(msg)


class Orchestrator:
    class Message:
        def __init__(self, task_id, status, track):
            if status not in ['starting', 'downloading', 'converting', 'querying', 'finished', 'error']:
                raise ValueError("Status {} is not allowed".format(status))

            self.task_id = task_id
            self.status = status
            self.track = track

    class Task:
        def __init__(self, task_id, url):
            self.task_id = task_id
            self.url = url

    def __init__(self, nthreads=1):
        self.task_queue = queue.Queue()
        self.msg_queue = queue.Queue()
        self.worker_thread = threading.Thread(self.worker, args=[self])

    def worker(self):
        vh = VariableHook()
        ydl_opts = {
            'postprocessors': [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'mp3',
            }],
            'progress_hooks': [vh.forward_hook],
            'outtmpl': "%(title)s.%(id)s.%(ext)s",
            'logger': SilentLogger()
        }
        with youtube_dl.YoutubeDL(ydl_opts) as ytdl:
            for task in self.task_queue.get():
                download.download(task, ytdl, vh, self)

    def start(self):
        self.worker_thread.start()
