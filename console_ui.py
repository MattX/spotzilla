from orchestrator import Orchestrator
import sys


class BColors:
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'


def bold(s):
    return BColors.BOLD + s + BColors.ENDC


def run(urls):
    orchestrator = Orchestrator()
    orchestrator.start()

    tracks = []

    for url in urls:
        orchestrator.task_queue.put(Orchestrator.Task(0, url))
        rep = orchestrator.msg_queue.get()
        while rep.status not in ['finished', 'error']:
            print("I  Received message {} for track {}".format(rep.status, rep.track))
            if rep.status == 'started':
                print("{}=> Downloading {}.{}".format(BColors.HEADER, url, BColors.ENDC))
                print("   Starting", end="")
            elif rep.status == 'downloading':
                print("\r   Downloading...          ", end="")
            elif rep.status == 'converting':
                print("\r   Converting...           ", end="")
            elif rep.status == 'querying':
                print("\r   Done.                   ")
                print("   Video title is {}. Querying on last.fm... ".format(rep.track.vid_title), end="")
            sys.stdout.flush()
        tracks.append(rep.track)

        #         print("\n   Best found: {} - {}. ".format(bold(best_artist), bold(best_title)), end="")
#         print("{}Saving information.{}".format(BColors.OKGREEN, BColors.ENDC))
#        print("{}I'll need some help.{}".format(BColors.WARNING, BColors.ENDC))

    print("=> Downloading done.")

    for track in tracks:
        if track.need_help:
            continue

        print("   Track {}: written as {} - {}.".format(bold(track.vid_title), bold(track.artist), bold(track.title)))

    for track in tracks:
        if not track.need_help:
            continue

        print("   Track {}:".format(bold(track.vid_title)))
        in_artist = input("     Artist [{}]? ".format(track.artist)).strip()
        if in_artist:
            track.artist = in_artist

        in_title = input("     Title [{}]? ".format(track.title)).strip()
        if in_title:
            track.title = in_title

        track.write()

    print("=> All set.")
