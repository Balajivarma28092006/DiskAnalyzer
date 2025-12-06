#!/bin/bash
# Setup script for Disk Monitor

echo "Setting up Disk Usage Monitor..."

# Create log directory
sudo mkdir -p /var/log/disk-monitor
sudo chmod 755 /var/log/disk-monitor

# Make scripts executable
chmod +x disk_monitor.py test_smtp.py

echo "Setup complete!"
echo ""
echo "To configure email, set these environment variables:"
echo "export SMTP_SENDER_EMAIL=your_email@gmail.com"
echo "export SMTP_RECEIVER_EMAIL=recipient@example.com"
echo "export SMTP_PASSWORD=your_app_password"
echo ""
echo "Test email with: python3 test_smtp.py"
echo "Run monitor with: python3 disk_monitor.py --email"
