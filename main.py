import argparse
import console_ui

parser = argparse.ArgumentParser()
parser.add_argument('--ui', choices=['console', 'tk'], default='console', help='choose user interface type')
parser.add_argument('urls', nargs='+')
args = parser.parse_args()

console_ui.run(args.urls)
