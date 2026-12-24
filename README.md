# Charge Sentinel

Charge Sentinel is a Fedora-first GNOME Shell extension that protects supported laptop batteries from spending months at 100% charge.

It adds a compact status icon and a Quick Settings tile to GNOME. The tile shows the current battery state, applies practical charge-limit presets, and opens settings for custom limits.

## What it controls

On laptops whose Linux battery driver exposes charge thresholds, Charge Sentinel tells the embedded controller to:

- start charging below a chosen lower limit;
- stop charging at a chosen upper limit;
- optionally pause charging immediately while the charger remains connected.

It does **not** cut AC power or pretend to work on unsupported hardware. For example, ThinkPads expose these controls through `thinkpad_acpi` at `/sys/class/power_supply/BAT*/charge_control_{start,end}_threshold`.

The first fully functional target is Fedora with GNOME Shell 50 and modern
ThinkPads. The extension metadata currently declares compatibility with GNOME
Shell 50; later GNOME major versions require validation before they are claimed
as supported. The helper auto-detects supported batteries before it writes
anything. The project includes a capability model for Windows, macOS, and
ChromeOS so future adapters can represent their limits honestly, but the
released application controls charge settings only through the supported Linux
sysfs path. See [the platform support matrix](docs/platform-support.md).

## Presets

| Preset | Start | Stop | Intended use |
| --- | ---: | ---: | --- |
| Desk | 75% | 80% | Laptop stays connected most of the time |
| Balanced | 70% | 85% | Mix of desk and portable use |
| Optimal | 20% | 95% | Your preferred broad operating range |
| Travel | 96% | 100% | Maximum runtime for a trip |

Users can set custom values as well. A wide range such as 20% → 100% is technically valid on supported ThinkPads, but it is not the default because it does not limit time spent at a high state of charge.

Firmware may still reject a syntactically valid threshold. The helper reads
back every update, attempts to restore the previous values if it fails, and
reports when it cannot verify that restoration.

## Architecture

```text
Shared capability model
  ├─ reports the real ranges and actions for an OS/vendor adapter
  ├─ prevents invalid presets from being offered
  └─ treats native-only and unsupported platforms distinctly

Fedora GNOME Shell extension
  ├─ reads battery status from /sys/class/power_supply
  └─ invokes a narrowly scoped Polkit helper for changes
       └─ validates values and writes only known battery-control files
```

The GNOME extension never runs as root. The helper only accepts a battery name discovered beneath `/sys/class/power_supply`, validates threshold ranges, and writes the two kernel-supported controls.

On systems with more than one supported battery, the Quick Settings tile offers
a battery picker. It shows each battery's current charge and status, and an
**Automatic** option restores the default detected battery.

The active preset is marked in Quick Settings. Custom limits show their exact
range and are disabled until the start value is lower than the stop value, so
an invalid configuration never reaches the administrator helper.
Use **Refresh battery status** to re-detect charge-threshold support immediately
after a battery, dock, or firmware state changes.

## Development

Requirements: Fedora with GNOME Shell 50, `gjs`, `gnome-extensions`, `glib2`,
Node.js, Python 3, and Polkit.

```bash
make validate
make package
```

The generated extension bundle is placed in `dist/`.

## Install on Fedora

The project releases a local RPM for Fedora systems running GNOME Shell 50.
After downloading the release RPM, install it with:

```bash
sudo dnf install ./charge-sentinel-0.1.1-1.fc44.noarch.rpm
```

Log out and back in before enabling the extension. GNOME Shell scans system extensions when the session starts. Then run:

```bash
gnome-extensions enable charge-sentinel@subinz1.github.io
```

The package installs the extension system-wide, plus the root-owned helper and its Polkit policy. It does not enable the extension automatically for every user.

If anything does not appear after login, run the read-only diagnostic command:

```bash
charge-sentinel-doctor
```

It reports missing package components and gives the exact next step without changing any charge setting.
For automation, `charge-sentinel-doctor --check` emits the same JSON report and
returns a non-zero status when the installation needs attention.
The diagnostic also verifies the helper's capability module, which is required
for privileged battery updates to start successfully.

To build the RPM from a checkout:

```bash
sudo dnf install rpm-build
make rpm
```

The RPM is written to `build/rpmbuild/RPMS/noarch/`.

For a local installation, review the files first, then run:

```bash
bash install.sh
```

This installs the extension for the current user and asks for administrator authentication only to install the root-owned helper and its Polkit rule. Restart the GNOME Shell session or log out and back in after installation on Wayland.

Choose either the RPM or the local installer for a system. The local installer
refuses to overwrite an RPM installation; update packaged installs with `dnf`
instead.

## Current hardware support

Charge Sentinel detects the standard Linux `charge_control_start_threshold`, `charge_control_end_threshold`, and optional `charge_behaviour` attributes. Actual support and valid ranges are determined by the laptop firmware and its kernel driver.

For the ThinkPad P1 Gen 7 used during development, the driver exposes both threshold controls and `auto`, `inhibit-charge`, and `force-discharge` charge behaviours. Charge Sentinel only surfaces the safe `auto` and `inhibit-charge` behaviours.
