# CP317B-Project-Group_2
CP317 B Group Project.

**System Security & Update Manager:** a desktop app (Python, PySide6) and a REST API (Java, Spring Boot) that list the devices on a network and flag outdated ones.

## You need
- For source development/builds: JDK 25 or newer and Python 3.10 or newer.
- The packaged Windows app includes its Java runtime and does not require a separate Python or Java installation.

## Set up once
macOS / Linux:
```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```
Windows:
```bat
py -m venv .venv
.venv\Scripts\pip install -r requirements.txt
```
## Run
On Windows, double-click `dist\PorchLight\PorchLight.exe`. 
One the first start up it will say windows portated your pc click on more info then click run anyway to run the application.

Copy the entire `dist\PorchLight` folder when moving or sharing the app; it contains the bundled backend and Java runtime. The packaged app stores its database and backend log under `%LOCALAPPDATA%\PorchLight`.

### Run from source
```bash
.venv/bin/python run.py
```
Windows: `.\.venv\Scripts\python.exe run.py`. If it cannot find Java, set `JAVA_HOME` to your JDK 25 or newer folder. Source-run errors are in `backend.log`.

### Build the Windows bundle
From the project root, with `JAVA_HOME` set to a JDK 25 or newer:
```powershell
cd .\cp317-backend
.\mvnw.cmd clean package -DskipTests
cd ..
jlink --module-path "$env:JAVA_HOME\jmods" --add-modules ALL-MODULE-PATH --strip-debug --no-header-files --no-man-pages --compress=2 --output .\cp317-backend\jre27
.\.venv\Scripts\python.exe -m PyInstaller --clean --noconfirm .\PorchLight.spec
```
Run the `jlink` command once. Reuse the existing runtime on later builds; if changing JDK versions, remove the generated `cp317-backend\jre27` folder before running `jlink` again. The resulting app is in `dist\PorchLight`; share the entire folder, not only the EXE.

### Or make it a Mac app
```bash
sh make_mac_app.sh
```
This makes **Device Manager.app** in your Applications folder, so you can open it from Launchpad, Spotlight or the Dock. It runs this project folder, so run the script again if you move the folder. Errors go to `~/Library/Logs/DeviceManager.log`.

## Using it
- The app opens on what needs your attention: new devices ("Is this yours?"), ones you don't recognise, and your outdated ones. **Show all devices** has the full table.
- **Register device:** add one by hand (name, IPv4 or IPv6 address, version, optional type).
- **Scan network:** pings the 254 addresses around your computer and adds what answers. Some devices ignore pings. Only scan networks you have permission to scan.
- **IPv6-only networks** (some phone hotspots): the scan sends one ping to all neighbours instead of trying each address. It works on macOS and Linux, and misses devices that ignore the ping.
- **Update status:** macOS, iOS, Windows, Ubuntu and Android are checked against [endoflife.date](https://endoflife.date) (needs internet; only the product name is sent). Windows, Ubuntu and Android can only be shown as supported or not. **Latest versions** overrides this by hand.
- **This computer:** each scan fills in its type and version automatically and marks it **Mine**.
- **Names:** devices that describe themselves (UPnP, Bonjour) are shown by that name.
- **Not reporting:** the app cannot read this device's version. Press **Get version** on its row to text the owner a link (their device then fills in that row) or type the version in. Your own such devices get a card saying how to check, and **I checked it** records it for 90 days.
- **Safety check:** each scan looks for Telnet, FTP, screen sharing and video streams on devices you marked **Mine**. Finding nothing does not prove a device is safe.
- **Rescan every 15 min:** off until you tick it.

## Fleet: automatic checks on every computer (recommended)
[Fleet](https://fleetdm.com) is an open-source device manager. Its agent on each computer reports the system version, installed apps with known security flaws, and security checks (firewall, disk encryption and more, in `fleet/policies.yml`). The app reads Fleet and shows problems with plain fixes, so nothing has to be typed in.

Set up once on the computer that runs the app (needs Docker; on a Mac, `brew install colima docker docker-compose && colima start`):
```bash
fleetctl preview --no-hosts
fleetctl apply -f fleet/policies.yml
fleetctl package --type=pkg --fleet-url=https://localhost:8412 --enroll-secret=SECRET --insecure --fleet-desktop
```
`fleetctl get enroll_secret` shows the secret. Double-click the `.pkg` to enroll a Mac. For other computers, build the package with this computer's network address instead of `localhost`. The preview server is for trying Fleet; use a real Fleet deployment for anything long-lived.

## Add a device
Press **+** (Add a device) and pick what you're adding:
- **This computer:** added straight away, and it reports its own version.
- **Someone else's computer** or **a phone or tablet:** shows a QR code and a one-time link (copy it or **Send by text**).
  They open it, see what is shared, and tap **Agree**. The page detects their device:
  - **Mac:** **Download for Mac**, then open the file. It installs Fleet's agent, which reports updates and security checks by itself. Needs Fleet running on this computer (see above); otherwise they get a Terminal line instead.
  - **Linux:** one Terminal line for the helper.
  - **Windows:** not yet; they share their version instead.
  - **Phone or tablet:** they confirm the version and tap **Share**, and open the page again after updating.
- **TV, printer or other:** scan the network, or type its details in.

They can stop at any time from the page, which deletes their data. The page also shows how to remove the Mac app.

The Mac installer is built for this computer's current address the first time it is needed (about 30 seconds). It is unsigned, so Macs show a warning the first time it is opened.

How it is protected:
- Only the app on this computer can use the device list. Anyone else can reach only the join page, the helper and their own device's data.
- Links work once and expire after 7 days. Only hashes of links and device codes are stored.
- On your Wi-Fi the link is plain `http`, so codes travel unencrypted. To invite people elsewhere, the backend has to be put online behind `https`.

## Checks
```bash
python3 utils/version.py
python3 utils/vendor.py
python3 utils/scan6.py
python3 utils/attention.py
python3 utils/discover.py
python3 utils/advice.py
python3 -m utils.releases
python3 -m utils.ports
cd cp317-backend && sh mvnw test
```

## Known limits
- Devices are saved in `cp317-backend/data/`. Delete that folder to start fresh.
- The API has no login, and anyone on your network can reach it. Do not run it on shared Wi-Fi.
- Latest versions are saved only on the computer running the app.
- The status stored by the backend is always `UPDATED`; the app works out the status it shows.

## Credits
`utils/oui.csv` is the IEEE MA-L list from https://standards-oui.ieee.org/oui/oui.csv, used to name device makers.
