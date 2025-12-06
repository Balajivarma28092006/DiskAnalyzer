#!/usr/bin/env python3
"""
Disk Usage Analyzer & Notifier - Config File Version
"""

import argparse
import json
import logging
import os
import smtplib
import subprocess
import sys
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText


class DiskMonitor:
    def __init__(self, config_file="disk_config.json"):
        self.config = self.load_config(config_file)
        self.setup_logging()

    def load_config(self, config_file):
        """Load configuration from JSON file"""
        default_config = {
            "threshold": 80,
            "large_file_size": 100,
            "smtp_sender_email": "",
            "smtp_receiver_email": "",
            "smtp_password": "",
            "smtp_server": "smtp.gmail.com",
            "smtp_port": 587,
        }

        BASE_DIR = os.path.dirname(os.path.abspath(__file__))
        CONFIG_PATH = os.path.join(BASE_DIR, "disk_config.json")

        if os.path.exists(CONFIG_PATH):
            try:
                with open(CONFIG_PATH, "r") as f:
                    user_config = json.load(f)
                    default_config.update(user_config)
                print(f"Loaded configuration from {config_file}")
            except Exception as e:
                print(f"Error loading config file: {e}")
        else:
            print(f" Config file {config_file} not found. Using defaults.")
            print("   Create disk_config.json with your email settings.")

        return default_config

    def setup_logging(self):
        """Setup logging to file and console"""
        log_dir = "/var/log/disk-monitor"
        os.makedirs(log_dir, exist_ok=True)

        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s - %(levelname)s - %(message)s",
            handlers=[
                logging.FileHandler(f"{log_dir}/disk-monitor.log"),
                logging.StreamHandler(sys.stdout),
            ],
        )
        self.logger = logging.getLogger(__name__)

    def run_command(self, cmd):
        """Execute shell command safely"""
        try:
            result = subprocess.run(
                cmd, shell=True, capture_output=True, text=True, check=True
            )
            return result.stdout.strip()
        except subprocess.CalledProcessError as e:
            self.logger.error(f"Command failed: {cmd} - Error: {e}")
            return None

    def check_disk_usage(self):
        """Check disk usage using df command"""
        self.logger.info("Checking disk usage...")

        try:
            df_output = self.run_command("df -h")
            if not df_output:
                return None

            alerts = []
            lines = df_output.split("\n")[1:]  # Skip header

            for line in lines:
                if not line.strip():
                    continue

                parts = line.split()
                if len(parts) < 6:
                    continue

                filesystem = parts[0]
                size = parts[1]
                used = parts[2]
                avail = parts[3]
                use_percent = int(parts[4].replace("%", ""))
                mount_point = parts[5]

                # Skip special filesystems
                if any(
                    x in mount_point
                    for x in ["/mnt/c", "/snap", "/dev", "/proc", "/sys"]
                ):
                    continue

                self.logger.info(
                    f"FS: {filesystem} | Mount: {mount_point} | Used: {use_percent}%"
                )

                if use_percent >= self.config["threshold"]:
                    alert_msg = f"ALERT: {mount_point} is {use_percent}% full ({used} used of {size})"
                    alerts.append(alert_msg)
                    self.logger.warning(alert_msg)

            return alerts

        except Exception as e:
            self.logger.error(f"Error checking disk usage: {e}")
            return None

    def find_large_files(self, path="/home", max_results=10):
        """Find large files in safe paths"""
        self.logger.info(
            f"Searching for large files (> {self.config['large_file_size']}MB) in {path}..."
        )

        try:
            cmd = f"find {path} -type f -size +{self.config['large_file_size']}M -exec ls -lh {{}} \\; 2>/dev/null | head -{max_results}"
            output = self.run_command(cmd)

            large_files = []
            if output:
                lines = output.split("\n")
                for line in lines:
                    if line.strip():
                        large_files.append(line.strip())
                        self.logger.info(f"Large file: {line.strip()}")

            if not large_files:
                self.logger.info("No large files found")

            return large_files

        except Exception as e:
            self.logger.error(f"Error finding large files: {e}")
            return []

    def analyze_directory_sizes(self, path="/home", depth=2):
        """Analyze directory sizes"""
        self.logger.info(f"Analyzing directory sizes in {path}...")

        try:
            cmd = f"du -h --max-depth={depth} {path} 2>/dev/null | sort -hr | head -10"
            output = self.run_command(cmd)

            dir_sizes = []
            if output:
                lines = output.split("\n")
                for line in lines:
                    if line.strip():
                        parts = line.split("\t")
                        if len(parts) == 2:
                            size, dir_path = parts
                            dir_sizes.append((size, dir_path))
                            self.logger.info(f"Dir size: {size} - {dir_path}")

            if not dir_sizes:
                self.logger.info("No directory size data available")

            return dir_sizes

        except Exception as e:
            self.logger.error(f"Error analyzing directory sizes: {e}")
            return []

    def send_email_alert(self, subject, message):
        """Send email alert using SMTP with Gmail"""
        if not self.config["smtp_sender_email"] or not self.config["smtp_password"]:
            self.logger.warning("Email configuration missing. Cannot send email.")
            print("Email not configured. Create disk_config.json with email settings.")
            return False

        try:
            sender_email = self.config["smtp_sender_email"]
            receiver_email = self.config["smtp_receiver_email"]
            password = self.config["smtp_password"]
            smtp_server = self.config["smtp_server"]
            smtp_port = self.config["smtp_port"]

            # Create the email
            msg = MIMEMultipart()
            msg["From"] = sender_email
            msg["To"] = receiver_email
            msg["Subject"] = subject

            msg.attach(MIMEText(message, "plain"))

            # Connect to SMTP server
            with smtplib.SMTP(smtp_server, smtp_port) as server:
                server.starttls()  # Secure the connection
                server.login(sender_email, password)
                server.sendmail(sender_email, receiver_email, msg.as_string())

            self.logger.info(f"Email alert sent successfully to {receiver_email}")
            return True

        except Exception as e:
            self.logger.error(f"Failed to send email: {e}")
            return False

    def generate_report(self, alerts, large_files, dir_sizes):
        """Generate a summary report"""
        report = []
        report.append("=== DISK USAGE REPORT ===")
        report.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append(f"Threshold: {self.config['threshold']}%")
        report.append("")

        if alerts:
            report.append("--- ALERTS ---")
            report.extend(alerts)
        else:
            report.append("No disk usage alerts - all systems normal")

        if large_files:
            report.append("")
            report.append("--- LARGE FILES ---")
            report.extend(large_files[:5])

        if dir_sizes:
            report.append("")
            report.append("--- LARGEST DIRECTORIES ---")
            for size, path in dir_sizes[:3]:
                report.append(f"{size}\t{path}")

        return "\n".join(report)

    def run_analysis(self, send_email=False):
        """Run complete disk analysis"""
        self.logger.info("Starting disk analysis...")

        # Perform checks
        alerts = self.check_disk_usage() or []
        large_files = self.find_large_files(path="/home")
        dir_sizes = self.analyze_directory_sizes(path="/home")

        # Generate report
        report = self.generate_report(alerts, large_files, dir_sizes)

        # Save report to file
        report_dir = "/var/log/disk-monitor"
        os.makedirs(report_dir, exist_ok=True)
        report_file = (
            f"{report_dir}/report-{datetime.now().strftime('%Y%m%d-%H%M%S')}.txt"
        )

        with open(report_file, "w") as f:
            f.write(report)

        self.logger.info(f"Report saved to: {report_file}")

        # Print report to console
        print("\n" + "=" * 50)
        print(report)
        print("=" * 50)

        # Send email if requested
        if send_email:
            self.send_email_alert("Disk Usage Alert", report)

        return len(alerts) > 0


def main():
    parser = argparse.ArgumentParser(description="Disk Usage Analyzer & Notifier")
    parser.add_argument(
        "--config",
        default="disk_config.json",
        help="Configuration file (default: disk_config.json)",
    )
    parser.add_argument("--threshold", type=int, help="Override threshold from config")
    parser.add_argument(
        "--large-file-size", type=int, help="Override large file size from config"
    )
    parser.add_argument(
        "--email", action="store_true", help="Send email alerts if threshold exceeded"
    )

    args = parser.parse_args()

    # Create monitor
    monitor = DiskMonitor(config_file=args.config)

    # Override config if command line arguments provided
    if args.threshold:
        monitor.config["threshold"] = args.threshold
    if args.large_file_size:
        monitor.config["large_file_size"] = args.large_file_size

    # Run analysis
    has_alerts = monitor.run_analysis(send_email=args.email)
    sys.exit(1 if has_alerts else 0)


if __name__ == "__main__":
    main()
