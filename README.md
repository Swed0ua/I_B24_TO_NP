# I_B24_TO_NP - Setup and Autostart Guide

## Overview
Integration service for Bitrix24 to Nova Poshta automation connecting Bitrix24 CRM with Nova Poshta shipping API.

## Files
- Main entry point: `b24_handler.py`
- API controller: `nw_post_controller.py`
- Configuration: `config.py`
- Port: 5050 (default, configurable in `config.py`)

---

## Linux/Unix Autostart Setup

### 1. Create systemd service file

```bash
sudo nano /etc/systemd/system/AC_I_B24_TO_NP.service
```

### 2. Service file content

**Note**: Update paths below with your actual project directory.

```ini
[Unit]
Description=Bitrix24 to Nova Poshta Integration Service
After=network.target
Wants=network.target

[Service]
Type=simple
User=root
Group=root
WorkingDirectory=/path/to/I_B24_TO_NP
Environment=PATH=/path/to/I_B24_TO_NP/venv/bin
Environment=PYTHONPATH=/path/to/I_B24_TO_NP
ExecStart=/path/to/I_B24_TO_NP/venv/bin/python b24_handler.py
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal
SyslogIdentifier=AC_I_B24_TO_NP

# Security settings
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ReadWritePaths=/path/to/I_B24_TO_NP

[Install]
WantedBy=multi-user.target
```

### 3. Initialize and enable service

```bash
# Reload systemd
sudo systemctl daemon-reload

# Enable autostart
sudo systemctl enable AC_I_B24_TO_NP

# Start service
sudo systemctl start AC_I_B24_TO_NP

# Check status
sudo systemctl status AC_I_B24_TO_NP
```

---

## Service Management Commands

### Start service
```bash
sudo systemctl start AC_I_B24_TO_NP
```

### Stop service
```bash
sudo systemctl stop AC_I_B24_TO_NP
```

### Restart service
```bash
sudo systemctl restart AC_I_B24_TO_NP
```

### Check status
```bash
sudo systemctl status AC_I_B24_TO_NP
```

### View logs
```bash
# Follow logs in real-time
sudo journalctl -u AC_I_B24_TO_NP -f

# View last 50 log entries
sudo journalctl -u AC_I_B24_TO_NP -n 50

# View all logs
sudo journalctl -u AC_I_B24_TO_NP
```

---

## Verification

### Check if API is responding
```bash
curl -X POST http://localhost:5050/updateLeadNovaPoshta
```

### Check if process is running
```bash
ps aux | grep "python b24_handler.py"
```

### Check if port is open
```bash
netstat -tulpn | grep 5050
```

### List all services
```bash
sudo systemctl list-units --type=service
```

---

## Manual Start (Development)

```bash
# Activate virtual environment
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Ensure config.py exists with proper configuration
# Update config.py with your actual values

# Run the service
python b24_handler.py
```

---

## Configuration

Edit `config.py` file with the following variables:

```python
# BITRIX24
BITRIX_WEBHOOK_URL = "https://your-domain.bitrix24.eu/rest/your-webhook/"
FLASK_HOST = "0.0.0.0"
FLASK_PORT = 5050

# TOKENS
NP_API_TOKEN_1 = "your_token_1"
NP_API_TOKEN_2 = "your_token_2"
NP_API_TOKEN_3 = "your_token_3"

# SENDER NP department
SENDER_ADDRES_REF = "your_address_ref"
SENDER_CITY_REF = "your_city_ref"

# DEALS ID
NEW_DEAL_ID = "C8:NEW"
SUCCES_DEAL_ID = "C8:UC_68JWXO"
ERROR_DEAL_ID = "C8:UC_0KT9OQ"

# FIELDS DEAL ID
RESULT_WORK_STATUS_FIELD = "UF_CRM_1731553429791"
TTH_ID_FIELD = "UF_CRM_1683022066"

# MESSAGE
INVOICE_DESC = "Смарт каса Pro"
```

---

## Project Structure

```
I_B24_TO_NP/
├── b24_handler.py          # Main Flask application
├── nw_post_controller.py   # Nova Poshta API controller
├── config.py              # Configuration file
├── requirements.txt       # Python dependencies
├── README.md             # This file
├── error.log             # Error logs
├── sent.log              # Sent invoices logs
├── htmls/                # HTML templates
│   ├── Fedoran.html
│   ├── Lebid.html
│   └── Ostroshkov.html
└── index.html            # Web interface
```

---

## Environment Setup

1. **Clone repository**
   ```bash
   git clone <repository-url>
   cd I_B24_TO_NP
   ```

2. **Create virtual environment**
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure settings**
   - Edit `config.py` with your credentials and API tokens
   - Update Bitrix24 webhook URL
   - Set up Nova Poshta API tokens

5. **Test the application**
   ```bash
   python b24_handler.py
   ```

6. **Setup autostart**
   - Follow the Linux/Unix Autostart Setup section above

---

