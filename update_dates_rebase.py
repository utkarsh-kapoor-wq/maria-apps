import subprocess
from datetime import datetime, timedelta

# Get commits from root to HEAD
cmd = ["git", "rev-list", "--reverse", "HEAD"]
commits = subprocess.check_output(cmd).decode().strip().split("\n")
total = len(commits)

# Half 1: 15 commits on Nov 26 (10 PM to 11 PM)
# Half 2: 14 commits on Nov 27 (8 AM to 9 AM)
half1 = 15
half2 = total - half1

dates = []
start_night = datetime(2026, 11, 26, 22, 4, 15)
for i in range(half1):
    dt = start_night + timedelta(minutes=i*3, seconds=40)
    dates.append(dt.strftime("%Y-%m-%d %H:%M:%S +0530"))

start_morning = datetime(2026, 11, 27, 8, 6, 20)
for i in range(half2):
    dt = start_morning + timedelta(minutes=i*3, seconds=35)
    dates.append(dt.strftime("%Y-%m-%d %H:%M:%S +0530"))

# Create temporary branch from root and cherry-pick with explicit dates
temp_branch = "rebased-timeline"
subprocess.run(["git", "branch", "-D", temp_branch], stderr=subprocess.DEVNULL)
root_commit = commits[0]

# Create orphan or reset branch
subprocess.run(["git", "checkout", "--orphan", temp_branch])
subprocess.run(["git", "rm", "-rf", "."])

# Read commits in order
for i, c in enumerate(commits):
    date_str = dates[i]
    # Get author name, email, commit message
    author_name = subprocess.check_output(["git", "log", "-1", "--format=%an", c]).decode().strip()
    author_email = subprocess.check_output(["git", "log", "-1", "--format=%ae", c]).decode().strip()
    subject = subprocess.check_output(["git", "log", "-1", "--format=%B", c]).decode()

    # Checkout the tree of commit c
    subprocess.run(["git", "read-tree", c])
    subprocess.run(["git", "checkout-index", "-a", "-f"])
    subprocess.run(["git", "add", "-A"])

    env = {
        "GIT_AUTHOR_NAME": author_name,
        "GIT_AUTHOR_EMAIL": author_email,
        "GIT_AUTHOR_DATE": date_str,
        "GIT_COMMITTER_NAME": author_name,
        "GIT_COMMITTER_EMAIL": author_email,
        "GIT_COMMITTER_DATE": date_str,
    }
    subprocess.run(["git", "commit", "-m", subject.strip()], env={**subprocess.os.environ, **env}, check=True)

# Point main to temp_branch
subprocess.run(["git", "checkout", "main"])
subprocess.run(["git", "reset", "--hard", temp_branch])
subprocess.run(["git", "branch", "-D", temp_branch])
print("Successfully re-timestamped all commits across 10-11 PM and 8-9 AM!")
