import pylast
from difflib import SequenceMatcher
import eyed3
import configparser
import sys
import logging


logger = logging.getLogger("download")


CONFIDENCE_THRESHOLD = 0.8


def similar(a, b):
    return SequenceMatcher(None, a, b).ratio()


class Track:
    def __init__(self, fname, vid_title, title, artist, search_results, need_help):
        self.fname = fname
        self.vid_title = vid_title
        self.title = title
        self.artist = artist
        self.search_results = search_results
        self.need_help = need_help

    def write(self):
        l = eyed3.load(self.fname)
        if self.artist:
            l.tag.artist = self.artist
        if self.title:
            l.tag.title = self.title
        l.tag.save()


def get_lastfm_network():
    c = configparser.ConfigParser()
    with open('settings') as cf:
        c.read_file(cf)
    c = c['auth']
    return pylast.LastFMNetwork(api_key=c['api_key'], api_secret=c['secret'], username=c['username'], password_hash=c['password_hash'])

network = get_lastfm_network()


def download(task, ytdl, variable_hook, orchestrator):
    """
    Do the heavy lifting
    """
    filename = None

    def hook(d):
        nonlocal filename
        if filename is None and d['status'] in ["downloading", "finished"]:
            filename = d['filename']
        if d['status'] == "downloading":
            orchestrator.msg_queue.put(orchestrator.Message(task.task_id, 'downloading', None))
        elif d['status'] == "finished":
            orchestrator.msg_queue.put(orchestrator.Message(task.task_id, 'converting', None))
    variable_hook.set_hook(hook)

    orchestrator.msg_queue.put(orchestrator.Message(task.task_id, 'started', None))
    info = ytdl.extract_info(task.url, download=True)

    vid_title = info["title"]
    track = Track(None, vid_title, None, None, None, True)
    presumed_title = None
    presumed_artist = None

    orchestrator.msg_queue.put(orchestrator.Message(task.task_id, 'querying', track))

    r = network.search_for_track("", vid_title)
    count = r.get_total_result_count()
    r = r.get_next_page()

    track.search_results = r

    if count == 0:
        print("   No results found.")
        score = 0
    else:
        best_title = r[0].title
        best_artist = r[0].artist.name
        print("   Best found: {} - {}. ".format(best_artist, best_title), end="")
        parts = [p.strip() for p in vid_title.split("-")]
        if len(parts) == 1:
            presumed_title = parts[0]
            score = similar(presumed_title, best_title)
        elif len(parts) == 2:
            presumed_artist = parts[0]
            presumed_title = parts[1]
            score = max(similar(parts[0], best_title) + similar(parts[1], best_artist),
                        similar(parts[1], best_title) + similar(parts[0], best_artist)) / 2
        else:
            score = 0

        print("   Confidence: {:.0f}%. ".format(score*100), end="")

    # Spin just in case the hook hasn't been called
    while filename is None:
        pass

    track.fname = ".".join(filename.split(".")[:-2] + ["mp3"])

    if score > CONFIDENCE_THRESHOLD:
        print("Saving information")
        track.artist = best_artist
        track.title = best_title
        track.need_help = False
        track.write()
    else:
        print("Need help")
        track.artist = presumed_artist
        track.title = presumed_title

    orchestrator.msg_queue.put(orchestrator.Message(task.task_id, 'finished', track))

