# Auto Backup Windows Folder

A high-performance, asynchronous Python backup utility engineered to automate the organization and archival of critical Windows directories (Desktop, Downloads, Documents). This tool systematically segregates and transitions user data into dynamically designated, date-stamped backup infrastructures.

*If you found this utility helpful, please consider giving it a ⭐ on GitHub!*

## ✨ Core Features

- **Dynamic Chronological Architecture:** Automatically structures and sorts files into `DD-MM-YYYY` dated archive environments, allowing for seamless historical data retrieval and auditing.
- **Asynchronous Parallel Processing:** Leverages native multi-threading protocols (operating on up to 8 concurrent threads by default) to drastically optimize I/O operations across heavily nested directories and large media sets.
- **Intelligent MD5 Hashing:** Ensures absolute data integrity. The engine actively calculates and verifies file signatures during transit to strictly skip redundant operations and seamlessly merge pre-existing directories (e.g., `Lightshot`) without spawning disorganized `(1)` copies.
- **Advanced CLI Telemetry:** Injects ANSI color-mapping into the integrated terminal console to provide immediate, highly readable operational analytics (Moved vs. Copied vs. Skipped).
- **Extensive System Logging:** Generates comprehensive, timestamped execution reports inside an independent `Logs/` directory for long-term operational monitoring.
- **Automated Lifecycle Management:** Safely ignores persistent Windows OS architecture lockouts (e.g., `My Music` protected junctions) and automatically scrubs its own empty runtime logs if zero operations were executed.

## 🚀 Getting Started

### Prerequisites
Engineered with zero dependency overhead. There are no external `pip` packages or virtual environments required.
- **Python 3.7+**

### Installation & Execution
1. Clone this repository directly to your preferred secure local drive.
2. Execute the primary operational script natively through the command line infrastructure, or utilize the provided batch runner configuration:

```bash
# Standard execution protocol
python backup_user_folders.py

# Execute utilizing 16 processing threads for maximized speed
python backup_user_folders.py --threads 16

# Execute a Dry Run to safely audit physical changes without modifying disks
python backup_user_folders.py --dry-run
```

Alternatively, initialize the backup sequence instantly by double-clicking the **`run.bat`** launcher on Windows environments.

## ⚙️ Configuration Flags

The core pipeline exposes a structured argument parser, empowering system administrators to precisely configure physical storage locations and runtime logic:

| Parameter | Function | Default Value |
| ------ | ------ | ------ |
| `--sources` | Space-delimited directories targeted for backup | `Desktop`, `Downloads`, `Documents` |
| `--dest-root` | The master repository where daily archive folders will deploy | *(The script's execution path)* |
| `--threads` | Determines the explicit maximum concurrent thread allocation | `8` |
| `--date-format` | Overrides the chronological naming convention syntax | `%d-%m-%Y` |
| `--dry-run` | Initiates audit telemetry to the console without disk write | `False` |

## 🛡️ Repository Integrity
This project pipeline ships with a pre-configured `.gitignore` payload exclusively engineered for this architectural setup. It strictly protects your source control environment from absorbing the `Logs/` directory or any massive, dynamically generated `[DD-MM-YYYY]` physical data backups, keeping your repository absolutely pristine.

<br/>

> **Made for the open-source community with ❤️**
