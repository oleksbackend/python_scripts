"""
This script is a command-line utility designed for monitoring disk space usage on a system. The main function of
the script is to search for and display information about disk partitions whose fill level exceeds a user-defined
threshold (expressed as a percentage).
"""

import json
import smtplib
import sys

import psutil
from tabulate import tabulate
from email.mime.text import MIMEText

EMAIL_SENDER = 'sender@example.com'
EMAIL_RECEIVER = 'receiver@example.com'
SMTP_SERVER = "smtp.example.com"
SMTP_PORT = 587
SMTP_USERNAME = 'admin'
SMTP_PASSWORD = 'password'

def get_disk_usage():
    disks = []
    for partition in psutil.disk_partitions(all=False):
        # exclude virtual FS
        if partition.fstype in ('tmpfs', 'devtmpfs', 'sysfs', 'proc', 'squashfs'):
            continue

        usage = psutil.disk_usage(partition.mountpoint)
        disks.append({
            'device': partition.device,
            'mount_point': partition.mountpoint,
            'total': usage.total,
            'used': usage.used,
            'free': usage.free,
            'percent_used': usage.percent
        })

    return disks


def get_problem_disks(disks, threshold_value):
    if not disks:
        return []

    return [disk for disk in disks if disk['percent_used'] >= threshold_value]


def save_log(disks):
    if not disks:
        return

    with open('alert.log', 'a') as file:
        for disk in disks:
            file.write(json.dumps(disk) + '\n')


def send_email(disks):
    if not disks:
        print('No disks with low space. Email not sent.')
        return

    msg_body = 'WARNING: Low disks space on:\n'
    for disk in disks:
        msg_body += f"{disk['mount_point']}; percent used is: {disk['percent_used']}%\n"

    msg = MIMEText(msg_body)
    msg['Subject'] = 'Low disk space alert'
    msg['From'] = EMAIL_SENDER
    msg['To'] = EMAIL_RECEIVER

    server = None
    try:
        print(f"\nConnect to SMTP server: {SMTP_SERVER}:{SMTP_PORT}")
        server = smtplib.SMTP(SMTP_SERVER, SMTP_PORT)
        server.set_debuglevel(1)

        server.starttls()
        server.login(SMTP_USERNAME, SMTP_PASSWORD)

        server.sendmail(EMAIL_SENDER, [EMAIL_RECEIVER], msg.as_string())

        print('Email sent successfully')
    except smtplib.SMTPException as e:
        print(f"Error sending email: {e}")

    except Exception as e:
        print(f"Unexpected error (email sending): {e}")

    finally:
        if server:
            server.quit()
            print("SMTP connection closed.")


if __name__ == '__main__':
    if len(sys.argv) == 1:
        print("You need to specify the disk fullness threshold.")
        sys.exit(1)

    threshold = int(sys.argv[1])
    print(f"Threshold set to: {threshold}%")

    problem_disks = get_problem_disks(get_disk_usage(), threshold)

    if problem_disks:
        print('\033[93m' + f"\nWARNING: Low disks space on {len(problem_disks)} disk(s)!\n" + '\033[0m')
        print(tabulate(problem_disks, headers="keys", tablefmt="plane"))
        save_log(problem_disks)

        send_email(problem_disks)
    else:
        print('\033[92m' + "\nNo disks space issues found.\n" + '\033[0m')
