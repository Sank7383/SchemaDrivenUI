# ESUI v3 — Embedded Schema UI

> **ESUI** = **E**mbedded **S**ystem **U**ser **I**nterface
>
> A lightweight protocol for microcontrollers (ESP8266, ESP32, Arduino) to describe
> forms and dashboards over MQTT — which a browser renders automatically.
> No HTML on the device. No web framework. Just text.

---

## What Changed in v3

| | v2 (old) | v3 (current) |
|--|--|--|
| **Line separator** | `\n` newline | `$` dollar sign |
| **Packet format** | Multi-line text | Single line per packet |
| **Transport** | WebSocket direct | MQTT + Python bridge |
| **`::` spacing** | ` :: ` (spaces around) | `::` (no spaces) |
| **Browser connect** | Direct WS to device | `esui_connect.html` → bridge → broker |
| **Auth** | None | Username + password on broker |

**v3 packet (single line, $ separated):**
```
#ESUI:3:M:1$WiFi$#GRP:Net$ssid|T|req|max=32::HomeNet$dhcp|B::1$#ENDGRP$save|U::Save$#END$
```

**v2 packet (multi-line):**
```
#ESUI:2:M:1
WiFi
ssid|T|req|max=32 :: HomeNet
dhcp|B :: 1
save|U :: Save
#END
```

The `$` separator is **1 byte** — same as `\n` — but survives MQTT brokers, serial buffers,
and AT-command parsers that silently strip or split on newline characters.

---

## The Big Picture

```
  ESP8266 / Python device
        │
        │  MQTT TCP port 1883
        │  Publishes:  home/app/out/{uid}
        │  Subscribes: home/app/in/{uid}
        ▼
  MQTT Broker  (Mosquitto, EMQX, HiveMQ...)
        │
        │  TCP port 1883
        ▼
  esui_bridge.py  (runs on your laptop/PC)
        │
        │  WebSocket  ws://localhost:8765
        ▼
  esui_connect.html  →  esui_panel_v3.html
  (connection setup)     (rendered device UI)
```

The browser **cannot open raw TCP sockets** — it cannot talk to Mosquitto on port 1883 directly.
The Python bridge translates between WebSocket (browser-friendly) and raw MQTT TCP.

---

## Glossary

| Word | Full Name | What It Is |
|------|-----------|------------|
| **ESUI** | Embedded System User Interface | The whole protocol |
| **Schema** | — | The text description of a UI page |
| **SEP** | Separator | `$` — the character between every field/line |
| **GRP** | Group | Named section that groups related fields (`<fieldset>`) |
| **ENDGRP** | End Group | Closes an open group |
| **Key** | — | Variable name sent on submit (e.g. `ssid`, `temp`) |
| **Type** | — | What kind of input: text, checkbox, slider, etc. |
| **Value** | — | Current/default value, after `::` |
| **Flags** | — | Extra options: `req`, `ro`, `min=`, `max=`, `dep=` … |
| **dep** | Dependency | Show/hide this field based on another field's value |
| **opt** | Options | Choices for dropdowns and radio buttons |
| **ro** | Read Only | Display only, user cannot edit |
| **req** | Required | Must be filled before submit |
| **hint** | Hint | Help text shown below the field |
| **unit** | Unit | Label next to value: `°C`, `%`, `dBm` |
| **pat** | Pattern | Regex validation rule |
| **UID** | Unique ID | Device identifier used in MQTT topic paths |
| **Bridge** | — | `esui_bridge.py` — translates WebSocket ↔ MQTT |

---

## Schema Packet Format

### Anatomy of a v3 schema

```
#ESUI:3:M:1$WiFi & Network$#GRP:Network$ssid|T|req|max=32::HomeNet$dhcp|B::1$ip|T|dep=dhcp:eq:0::192.168.1.100$#ENDGRP$save|U::Save$#END$
│           │               │            │                   │         │                                           │        │        │
│           │               │            │                   │         │                                           │        │        └─ always last
│           │               │            │                   │         └─ field with dependency rule               │        └─ button field
│           │               │            │                   └─ boolean field, value=1 (checked)                   └─ close group
│           │               │            └─ text field, required, max 32 chars, value=HomeNet
│           │               └─ open group named "Network"
│           └─ page title
└─ header: protocol:version:mode:page_id
```

### Header

```
#ESUI : 3 : M : 1
  │     │   │   │
  │     │   │   └── Page ID  — any integer you choose (1, 2, 3…)
  │     │   └────── Mode     — F=Form  V=View  M=Mixed
  │     └────────── Version  — always 3
  └──────────────── Magic    — marks start of ESUI packet
```

**Mode values:**

| Letter | Name | All fields | Use for |
|--------|------|-----------|---------|
| `F` | Form | Editable | Configuration pages |
| `V` | View | Read-only | Sensor dashboards |
| `M` | Mixed | Both | Pages with live data + editable config |

### Title

```
#ESUI:3:F:1$My Page Title$...
            └─ optional — plain text after the header $
               becomes the heading on the page tab
```

### Field syntax

```
key|type|flag|flag=value::current_value
│    │    │    │           │
│    │    │    │           └── value after :: (no spaces around ::)
│    │    │    └────────────── flag with value  e.g. max=32
│    │    └─────────────────── simple flag      e.g. req
│    └──────────────────────── type code        e.g. T
└───────────────────────────── key              e.g. ssid
```

> **Always `::` with no spaces.** `ssid|T::value` ✅ — `ssid|T :: value` ❌

### Packet end

```
...previous fields...$#END$
                      └─ required, always the last segment
```

---

## Field Types

| Code | Name | HTML | Use for |
|------|------|------|---------|
| `T` | Text | `<input type="text">` | SSID, hostname, any string |
| `P` | Password | `<input type="password">` | Passwords (shown as dots) |
| `N` | Number | `<input type="number">` | Port, count, integer |
| `B` | Boolean | `<input type="checkbox">` | On/off toggles |
| `S` | Select | `<select>` | Pick one from a dropdown |
| `R` | Radio | Radio group | Pick one, all options visible |
| `G` | Slider | `<input type="range">` | Brightness, volume, 0–255 |
| `C` | Color | `<input type="color">` | Color picker |
| `M` | Memo | `<textarea>` | Long text, JSON, scripts |
| `L` | Label | Read-only text | Live sensor readings |
| `W` | Bar | Progress bar | Percentages, levels |
| `X` | Separator | Horizontal rule + label | Visual divider |
| `U` | Button | `<button>` | Submit / action |
| `D` | Datetime | `<input type="datetime-local">` | Timestamps |

### Type examples

```
# Text input — SSID field
ssid|T|req|max=32|hint=WiFi network name::HomeNetwork

# Password — hidden input
pass|P|max=64|hint=Leave blank to keep current::

# Number — port field
port|N|min=1|max=65535::1883

# Boolean — checkbox
dhcp|B|hint=Auto IP from router::1

# Select — dropdown with options
channel|S|opt=1,2,3,4,5,6,7,8,9,10,11,12,13::6

# Select — with separate value and label
mode|S|opt=off:Disabled,on:Always On,auto:Auto,pulse:Pulse::auto

# Radio — same syntax as select, all options visible at once
priority|R|opt=low:Low,med:Medium,high:High::med

# Slider — range 0–255
led_r|G|min=0|max=255|unit=r|hint=Red channel::128

# Color picker
bg_color|C::#39d98a

# Textarea — multi-line
notes|M|max=500|hint=Optional notes::

# Label — read-only display value
temp|L|ro|unit=°C::23.4

# Progress bar — animated
hum|W|ro|min=0|max=100|unit=%::65

# Separator — visual divider
sep1|X::Advanced Settings

# Button — triggers form submit
save|U::Save & Reboot

# Datetime picker
schedule|D::2025-01-01T00:00
```

---

## Flags Reference

### Simple flags (just write the word)

| Flag | Meaning |
|------|---------|
| `req` | Required — user must fill before submitting |
| `ro` | Read-only — displayed but cannot be edited |
| `hide` | Hidden by default — use with `dep=` rules |

```
ssid|T|req::HomeNetwork        ← required field
uptime|L|ro::3h 22m            ← read-only label
secret|T|hide::value           ← hidden, revealed by a dep rule
```

### Value flags (write `flag=value`)

| Flag | Example | Meaning |
|------|---------|---------|
| `min=N` | `min=0` | Minimum number value, or minimum text length |
| `max=N` | `max=32` | Maximum number value, or maximum text length |
| `unit=X` | `unit=°C` | Unit label shown next to the value |
| `hint=X` | `hint=WiFi name` | Help text shown below the field |
| `pat=X` | `pat=[a-z0-9]+` | Regex pattern — value must match |
| `opt=X` | `opt=a,b,c` | Options for `S` (select) and `R` (radio) |
| `dep=X` | `dep=dhcp:eq:0` | Dependency rule (see next section) |

```
# min + max on text (character count)
ssid|T|req|min=1|max=32::HomeNetwork

# min + max on number (value range)
port|N|min=1|max=65535::1883

# unit label
temp|L|ro|unit=°C::23.4

# hint text
pass|P|hint=8 characters minimum|min=8::

# regex validation
hostname|T|pat=[a-z0-9\-]+|max=32::esp-device
```

---

## Groups

Groups wrap related fields into a labelled box (`<fieldset>` in HTML).

```
#GRP:Network$ssid|T|req::HomeNet$pass|P::$#ENDGRP$
└─ open      └─ fields inside         └─ close
```

**Rules:**
- `#GRP:Name` opens a group — spaces allowed in the name
- `#ENDGRP` closes the current group
- Every opened group must be closed before `#END`
- Fields outside any group appear without a box

**Full group example:**
```
#ESUI:3:M:1$WiFi$#GRP:Network$ssid|T|req|max=32::HomeNet$pass|P::$#ENDGRP$#GRP:IP$dhcp|B::1$ip|T|dep=dhcp:eq:0::192.168.1.100$#ENDGRP$save|U::Save$#END$
```

Formatted for readability (each `$` is a separator):
```
#ESUI:3:M:1
  WiFi
  #GRP:Network
    ssid|T|req|max=32::HomeNet
    pass|P::
  #ENDGRP
  #GRP:IP
    dhcp|B::1
    ip|T|dep=dhcp:eq:0::192.168.1.100
  #ENDGRP
  save|U::Save
#END
```

---

## Dependencies — Show/Hide Fields Dynamically

A dependency rule says: **"only show this field if another field has a certain value".**

### Syntax

```
field|T|dep=other_key:operator:value::default
              │         │        │
              │         │        └── the value to compare against
              │         └─────────── comparison operator
              └───────────────────── key of the field to watch
```

### Operators

| Op | Meaning | Example |
|----|---------|---------|
| `eq` | equals | `dep=dhcp:eq:0` — show when dhcp = 0 |
| `ne` | not equals | `dep=mode:ne:off` — show when mode ≠ off |
| `gt` | greater than | `dep=count:gt:5` — show when count > 5 |
| `lt` | less than | `dep=age:lt:18` — show when age < 18 |

### Examples

**Toggle IP fields based on DHCP checkbox:**
```
#ESUI:3:M:1$IP Config$dhcp|B|hint=Auto IP::1$ip|T|dep=dhcp:eq:0|hint=Static IP::192.168.1.100$gw|T|dep=dhcp:eq:0|hint=Gateway::192.168.1.1$save|U::Save$#END$
```

- `dhcp` checked (1) → `ip` and `gw` hidden
- `dhcp` unchecked (0) → `ip` and `gw` appear

**Show LED color sliders only when LED is on:**
```
#ESUI:3:M:2$LED$led_mode|S|opt=off:Off,on:On,pulse:Pulse::auto$led_r|G|min=0|max=255|dep=led_mode:ne:off::128$led_g|G|min=0|max=255|dep=led_mode:ne:off::200$led_b|G|min=0|max=255|dep=led_mode:ne:off::50$save|U::Apply$#END$
```

- `led_mode = off` → all three sliders hidden
- Any other mode → sliders appear

**Multi-level: show a field only when another dependent field is visible and has a value:**
```
#ESUI:3:M:3$MQTT$mqtt_en|B::0$broker|T|dep=mqtt_en:eq:1|hint=Broker IP::192.168.1.10$port|N|dep=mqtt_en:eq:1::1883$auth|B|dep=mqtt_en:eq:1|hint=Require auth::0$user|T|dep=auth:eq:1::admin$pass|P|dep=auth:eq:1:::$save|U::Save$#END$
```

**Rules about dependencies:**
- The watched key must exist in the same page
- Boolean fields use `1` (checked) and `0` (unchecked)
- Hidden fields are **not sent** in submit packets
- Multiple fields can watch the same key

---

## Options — Dropdowns and Radio Buttons

Used with `S` (select) and `R` (radio) types.

### Simple options (value = label)

```
channel|S|opt=1,2,3,4,5,6,7,8,9,10,11,12,13::6
```
All 13 options shown. Value and label are the same.

### Options with separate value and display label

```
mode|S|opt=off:Disabled,on:Always On,auto:Auto,pulse:Pulse::auto
              │   │
              │   └── Label shown to user in the dropdown
              └────── Value sent on submit
```

If user picks "Always On", the submit sends `mode=on` — not `mode=Always On`.

### Radio buttons (same syntax, all options visible)

```
priority|R|opt=low:Low,med:Medium,high:High,crit:Critical::med
```

---

## Packets Reference

### Schema — device → browser

Sent once when device connects (or on request). Browser renders the UI from this.

```
#ESUI:3:M:1$WiFi Config$#GRP:Network$ssid|T|req|max=32::HomeNet$pass|P::$dhcp|B::1$ip|T|dep=dhcp:eq:0::192.168.1.100$#ENDGRP$save|U::Save & Reboot$#END$
```

Broken down:
```
Segment             Meaning
──────────────────────────────────────────
#ESUI:3:M:1         header: v3, Mixed mode, page 1
WiFi Config         page title
#GRP:Network        open group
ssid|T|req|max=32::HomeNet   text field
pass|P::            password, empty default
dhcp|B::1           checkbox, checked by default
ip|T|dep=dhcp:eq:0::192.168.1.100   shown only when dhcp=0
#ENDGRP             close group
save|U::Save & Reboot   button
#END                end of packet
```

### Submit — browser → device

Sent when user clicks submit button.

```
#SUBMIT:1$ssid=MyNetwork$pass=secret99$dhcp=0$ip=10.0.0.50$#END$
```

**Rules:**
- First segment: `#SUBMIT:{page_id}`
- Each segment: `key=value`
- Hidden fields (dep rules hid them) are NOT included
- Read-only fields are NOT included
- Boolean: `1` = checked, `0` = unchecked
- Empty text: `key=` (equals with nothing after)
- Values containing `=` work fine — parser splits on first `=` only
- Last segment: `#END`

Example with all field types:
```
#SUBMIT:1$ssid=HomeNetwork$pass=$channel=6$hostname=my-esp$dhcp=0$ip=192.168.1.100$gw=192.168.1.1$#END$
```

### Response OK — device → browser

```
#OK:Settings saved! Rebooting in 3 seconds...$
```

Format: `#OK:{message}$`

Browser shows a **green toast notification**.

### Response Error — device → browser

```
#ERR:ssid:Network name cannot be empty$
```

Format: `#ERR:{field_key}:{message}$`

Browser:
1. Shows a **red toast** with the message
2. **Highlights the field** in red
3. **Scrolls to that field** automatically

### Update — device → browser

Pushes fresh values to already-rendered fields. No page reload.

```
#UPDATE:2$temp=24.1$hum=72$rssi=-71$heap=27840$uptime=3h 25m$#END$
```

Format: `#UPDATE:{page_id}$key=value$key=value$#END$`

**Rules:**
- Only update fields that actually changed — no need to send all fields every time
- Labels flash briefly to show they updated
- Progress bars animate smoothly
- Can update fields on any page regardless of which tab is active

### Connect handshake — browser → bridge

Sent by `esui_connect.html` to tell the bridge which broker to connect to.

```
#CONNECT:esp001$host=150.230.238.138$port=1883$user=admin$pass=secret$#END$
```

Format: `#CONNECT:{uid}$host=X$port=X$user=X$pass=X$#END$`

Bridge responds with `#OK:` on success or `#ERR:broker:...` on failure.

---

## Complete Examples

### Example 1 — WiFi Configuration Form

```
#ESUI:3:M:1$WiFi & Network$#GRP:Network$ssid|T|req|max=32|hint=Your WiFi network name::HomeNetwork$pass|P|max=64|hint=Leave blank to keep current::$channel|S|opt=1,2,3,4,5,6,7,8,9,10,11,12,13|hint=WiFi channel::6$hostname|T|max=32|pat=[a-z0-9\-]+|hint=Device hostname::esp-device$#ENDGRP$#GRP:IP Settings$dhcp|B|hint=Automatic IP from router::1$ip|T|dep=dhcp:eq:0|hint=Static IP address::192.168.1.100$subnet|T|dep=dhcp:eq:0|hint=Subnet mask::255.255.255.0$gw|T|dep=dhcp:eq:0|hint=Router gateway::192.168.1.1$dns|T|dep=dhcp:eq:0|hint=DNS server::8.8.8.8$#ENDGRP$#GRP:Status$rssi|L|ro|unit=dBm::-68$uptime|L|ro::3h 22m$fw|L|ro::1.4.2$#ENDGRP$save|U::Save & Reboot$#END$
```

### Example 2 — Sensor Dashboard (view only)

```
#ESUI:3:V:2$Sensor Dashboard$#GRP:Environment$temp|L|ro|unit=°C::23.4$hum|W|ro|min=0|max=100|unit=%::65$pressure|W|ro|min=900|max=1100|unit=hPa::1013$lux|W|ro|min=0|max=1000|unit=lx::420$#ENDGRP$#GRP:System$rssi|L|ro|unit=dBm::-68$heap|L|ro|unit=bytes::28432$uptime|L|ro::3h 22m$#ENDGRP$#END$
```

### Example 3 — LED Control with Conditionals

```
#ESUI:3:M:3$LED Control$#GRP:LED Mode$led_mode|S|opt=off:Off,on:Always On,auto:Auto (sensor),pulse:Pulse::auto$brightness|G|min=0|max=255|hint=Master brightness|dep=led_mode:ne:off::200$#ENDGRP$#GRP:Color$led_r|G|min=0|max=255|hint=Red|dep=led_mode:ne:off::0$led_g|G|min=0|max=255|hint=Green|dep=led_mode:ne:off::229$led_b|G|min=0|max=255|hint=Blue|dep=led_mode:ne:off::160$preview|C|dep=led_mode:ne:off::#00e5a0$#ENDGRP$#GRP:Pulse$speed|G|min=1|max=20|hint=Pulses per minute|dep=led_mode:eq:pulse::5$#ENDGRP$save|U::Apply$#END$
```

### Example 4 — MQTT Settings with Nested Dependencies

```
#ESUI:3:M:4$MQTT Settings$#GRP:Connection$mqtt_en|B|hint=Enable MQTT publishing::0$broker|T|dep=mqtt_en:eq:1|hint=Broker IP or hostname::192.168.1.10$port|N|dep=mqtt_en:eq:1|min=1|max=65535::1883$client_id|T|dep=mqtt_en:eq:1|max=32|hint=Unique client name::esp001$#ENDGRP$#GRP:Authentication$use_auth|B|dep=mqtt_en:eq:1|hint=Enable username + password::0$mqtt_user|T|dep=use_auth:eq:1|hint=Username::admin$mqtt_pass|P|dep=use_auth:eq:1|hint=Password::$#ENDGRP$#GRP:Topics$pub_topic|T|dep=mqtt_en:eq:1|hint=Publish sensor data to::sensors/esp001$sub_topic|T|dep=mqtt_en:eq:1|hint=Subscribe for commands::cmds/esp001$interval|N|dep=mqtt_en:eq:1|min=1|max=3600|unit=sec|hint=Publish interval::30$#ENDGRP$save|U::Save$#END$
```

### Example 5 — Multi-page Schema (send one after another)

Send page 1 (form), then immediately send page 2 (view). Browser creates two tabs.

**Page 1:**
```
#ESUI:3:M:1$WiFi Config$ssid|T|req::HomeNet$pass|P::$save|U::Save$#END$
```

**Page 2:**
```
#ESUI:3:V:2$Live Sensors$temp|L|ro|unit=°C::23.4$hum|W|ro|min=0|max=100|unit=%::65$#END$
```

Then push updates to page 2 every few seconds:
```
#UPDATE:2$temp=24.1$hum=68$#END$
```

---

## Full Packet Flow

```
DEVICE / PYTHON SCRIPT                         BROWSER (esui_panel_v3.html)
──────────────────────────────                 ────────────────────────────

1. Device powers on
2.                                             Browser opens esui_connect.html
3.                                             User enters broker IP, uid, password
4.                                             Clicks Connect
5.                                             esui_connect.html → bridge:
                                                 #CONNECT:esp001$host=1.2.3.4$port=1883$user=admin$pass=x$#END$
6. bridge connects to Mosquitto on TCP 1883
7. bridge subscribes: home/app/out/esp001
8. bridge → browser:  #OK:Connected!
9.                                             esui_connect.html opens esui_panel_v3.html

10. Device publishes to home/app/out/esp001:
    #ESUI:3:M:1$WiFi$...fields...$#END$        ← bridge forwards to browser
    #ESUI:3:V:2$Sensors$...fields...$#END$     ← browser renders two tabs

11.                                            User fills form, clicks Submit
12.                                            browser → bridge → MQTT home/app/in/esp001:
                                                 #SUBMIT:1$ssid=NewNet$dhcp=0$ip=10.0.0.1$#END$

13. Device reads from home/app/in/esp001
14. Device validates fields
15. Device publishes to home/app/out/esp001:
    #OK:Saved! Rebooting...                    ← bridge forwards → browser shows green toast
                                               (or #ERR:ssid:Too short  → highlights field red)

── Every 3 seconds ────────────────────────────────────────────────────────────

16. Device publishes:
    #UPDATE:2$temp=24.1$hum=68$lux=410$#END$  ← bridge → browser updates bars/labels live
```

---

## MQTT Topics

Topics follow this pattern and are automatically managed by the bridge:

| Topic | Direction | Contents |
|-------|-----------|----------|
| `home/app/out/{uid}` | Device → Browser | Schema, Update, OK, ERR packets |
| `home/app/in/{uid}` | Browser → Device | Submit, REQ packets |

Where `{uid}` is your device ID, e.g. `esp001`.

**Example with uid = `esp001`:**
```
Subscribe: home/app/out/esp001   (bridge listens for device output)
Publish:   home/app/in/esp001    (bridge forwards browser submits)
```

---

## Python API — `esui_bridge.py`

### Schema Builder

```python
from esui_bridge import ESUISchema

s = ESUISchema(page_id=1, mode='M', title='WiFi Config')

# Groups
s.group('Network')
s.text('ssid',    'HomeNet',      req=True, max=32,  hint='WiFi name')
s.password('pass', '',            max=64,             hint='Leave blank to keep')
s.select('channel', '6',          opts=['1','2','3','4','5','6','7','8','9','10','11','12','13'])
s.boolean('dhcp', True,                              hint='Auto IP')
s.text('ip',   '192.168.1.100',  dep={'key':'dhcp','op':'eq','val':'0'})
s.text('gw',   '192.168.1.1',   dep={'key':'dhcp','op':'eq','val':'0'})
s.end_group()

s.group('Status')
s.label('rssi',   '-68',  unit='dBm')
s.label('uptime', '0m 0s')
s.end_group()

s.button('save', 'Save & Reboot')

packet = s.build()
# Returns the complete $ separated string ready to publish over MQTT
```

### All Builder Methods

```python
s = ESUISchema(page_id, mode, title)  # mode: 'F', 'V', or 'M'

# Structure
s.group('Section Name')        # open a group
s.end_group()                  # close the group

# Fields
s.text('key', 'value',   **flags)          # T — text input
s.password('key', 'val', **flags)          # P — password input
s.number('key', 0,       **flags)          # N — number input
s.boolean('key', True,   **flags)          # B — checkbox
s.select('key', 'val',   opts=[], **flags) # S — dropdown
s.radio('key', 'val',    opts=[], **flags) # R — radio buttons
s.slider('key', 128,     **flags)          # G — range slider
s.label('key', 'val',    **flags)          # L — read-only text
s.bar('key', 65,         **flags)          # W — progress bar
s.separator('key', 'Title')                # X — visual divider
s.button('key', 'Label')                   # U — submit button

# Get the final packet
packet = s.build()  # → '#ESUI:3:M:1$Title$...$#END$'
```

### Available Flags for All Methods

```python
s.text('key', 'value',
    req   = True,                    # required field
    ro    = True,                    # read-only
    hide  = True,                    # hidden by default
    min   = 1,                       # min value or min character count
    max   = 32,                      # max value or max character count
    unit  = '°C',                    # unit label
    hint  = 'Enter something',       # help text
    pat   = '[a-zA-Z0-9]+',          # regex validation pattern
    dep   = {                        # dependency rule
        'key': 'other_field',
        'op':  'eq',                 # eq / ne / gt / lt
        'val': '1'
    },
    opts  = [                        # options for S and R types
        ('val1', 'Label 1'),         # tuple: (submit value, display label)
        ('val2', 'Label 2'),
        'val3',                      # plain string: value = label
    ],
)
```

### Parser

```python
from esui_bridge import ESUIParser

parser = ESUIParser()

# Detect packet type
ptype = parser.detect(raw)
# returns: 'schema' | 'submit' | 'update' | 'ok' | 'err' | 'connect' | 'unknown'

# Parse a submit packet
result = parser.parse_submit(raw)
# returns: {'page_id': 1, 'fields': {'ssid': 'MyNet', 'pass': 'secret'}}

# Validate fields against rules
rules = {
    'ssid': {'required': True, 'min_len': 1, 'max_len': 32},
    'pass': {'max_len': 64},
    'port': {'min': 1, 'max': 65535},
}
error = parser.validate(result['fields'], rules)
# returns None if valid, or ('field_key', 'error message') if invalid
```

### Response Builder

```python
from esui_bridge import ESUIResponse

# Success
ok_pkt = ESUIResponse.ok('Settings saved! Rebooting...')
# → '#OK:Settings saved! Rebooting...$'

# Error (highlights a specific field)
err_pkt = ESUIResponse.error('ssid', 'Cannot be empty')
# → '#ERR:ssid:Cannot be empty$'

# Live update
upd_pkt = ESUIResponse.update(2, {
    'temp':    '24.1',
    'hum':     '68',
    'pressure':'1015',
    'rssi':    '-71',
    'uptime':  '3h 25m',
})
# → '#UPDATE:2$temp=24.1$hum=68$pressure=1015$rssi=-71$uptime=3h 25m$#END$'
```

### Running the Bridge

```python
from esui_bridge import Bridge
import threading

bridge = Bridge(
    ws_port        = 8765,
    default_broker = 'localhost',
    default_port   = 1883,
    default_uid    = 'esp001',
    default_user   = 'admin',
    default_pass   = 'secret',
)
bridge.start()

# Bridge is now running in background threads
# Connect esui_connect.html to ws://localhost:8765
```

### Virtual Device Simulator

```python
from esui_bridge import VirtualDevice
import threading

dev = VirtualDevice(
    broker   = '150.230.238.138',
    port     = 1883,
    uid      = 'esp001',
    user     = 'admin',
    password = 'secret',
)

if dev.start():
    # Publishes WiFi/Sensor/LED schemas on connect
    # Runs live sensor simulation every 3 seconds
    threading.Thread(target=dev.run_sensor_loop, args=(3.0,), daemon=True).start()
```

---

## Running the Tools

```bash
# Run tests (no broker needed)
python3 esui_bridge.py --test

# Start bridge only — configure broker from connect page
python3 esui_bridge.py

# Start bridge + auto-connect to broker + virtual device demo
python3 esui_bridge.py --broker 150.230.238.138 --user admin --password secret

# Bridge only (for real ESP8266, no virtual device)
python3 esui_bridge.py --broker 150.230.238.138 --user admin --password secret --no-device

# Custom ports
python3 esui_bridge.py --ws-port 8765 --http-port 8080

# All options
python3 esui_bridge.py --help
```

**Then open** `esui_connect.html` in a browser.

---

## `esui_connect.html` — Connection Setup Page

Provides a UI to configure the bridge connection:

| Field | Example | Description |
|-------|---------|-------------|
| Bridge WS | `localhost:8765` | WebSocket address of `esui_bridge.py` |
| Broker host | `150.230.238.138` | Your Mosquitto server IP |
| Broker port | `1883` | Standard MQTT TCP port |
| Auth toggle | ON/OFF | Enable username + password |
| Username | `admin` | MQTT broker username |
| Password | `secret` | MQTT broker password (not saved) |
| Device ID | `esp001` | UID used in topic paths |

**Flow:**
1. Fill in fields → topics update live as you type
2. Click **Connect** → page sends `#CONNECT:` packet to bridge
3. Bridge connects to Mosquitto on TCP 1883 with your credentials
4. Bridge subscribes to `home/app/out/{uid}`
5. Green **⚡ Open Device Panel** button appears
6. Click it → opens `esui_panel_v3.html` in a new tab

Profiles are saved to `localStorage` (password is never saved).

---

## Common Mistakes

**❌ Spaces around `::` (v2 syntax — broken in v3)**
```
ssid|T|req :: HomeNetwork    ← WRONG in v3
ssid|T|req::HomeNetwork      ← correct
```

**❌ Using `\n` as separator (v2)**
```
ssid|T|req::HomeNet\ndhcp|B::1    ← WRONG
ssid|T|req::HomeNet$dhcp|B::1$    ← correct: use $
```

**❌ Forgetting `$` after `#END`**
```
...#END    ← WRONG — packet never terminates cleanly
...#END$   ← correct
```

**❌ Forgetting to close groups**
```
#GRP:Network$ssid|T::value$#END$    ← WRONG — missing #ENDGRP
#GRP:Network$ssid|T::value$#ENDGRP$#END$    ← correct
```

**❌ Duplicate page IDs**
```
#ESUI:3:F:1$Page A$...$#END$
#ESUI:3:V:1$Page B$...$#END$   ← WRONG — both use ID 1
#ESUI:3:V:2$Page B$...$#END$   ← correct — different IDs
```

**❌ Boolean values as `true`/`false`**
```
dhcp|B::true    ← WRONG
dhcp|B::1       ← correct (1=checked, 0=unchecked)
```

**❌ Dep watching a field on a different page**
```
# Page 1
enable|B::1

# Page 2
field|T|dep=enable:eq:1::value   ← WRONG — dep only works within same page
```

**✅ Correct dependency — use the field key not the label**
```
dhcp|B::1
ip|T|dep=dhcp:eq:0::192.168.1.1
         ↑ use "dhcp" (the key), not "DHCP" (what's displayed)
```

**✅ Dep on boolean: compare against `"1"` and `"0"` as strings**
```
enable|B::0
field|T|dep=enable:eq:1::value    ← show when enable is checked
field|T|dep=enable:eq:0::value    ← show when enable is unchecked
```

**✅ Values with `=` signs work fine**
```
token|T::abc==xyz    ← value is "abc==xyz", parser splits on first = only
```

---

## Quick Reference Card

```
═══════════════════════════════════════════════════════════════
 ESUI v3 QUICK REFERENCE
═══════════════════════════════════════════════════════════════

 SEPARATOR:    $ (dollar sign) between every segment

 SCHEMA:       #ESUI:3:{F|V|M}:{page_id}${title}$...fields...$#END$

 FIELD:        key|type|flag|flag=val::value$

 GROUP:        #GRP:Name$...fields...$#ENDGRP$

 TYPES:        T  text       P  password    N  number
               B  boolean    S  select      R  radio
               G  slider     C  color       M  textarea
               L  label      W  bar         X  separator
               U  button     D  datetime

 SIMPLE FLAGS: req  ro  hide

 VALUE FLAGS:  min=N  max=N  unit=X  hint=X  pat=X
               opt=v1:Label,v2:Label,...
               dep=other_key:eq|ne|gt|lt:value

 SUBMIT:       #SUBMIT:{page_id}$key=val$key=val$#END$

 OK:           #OK:{message}$

 ERROR:        #ERR:{field_key}:{message}$

 UPDATE:       #UPDATE:{page_id}$key=val$key=val$#END$

 CONNECT:      #CONNECT:{uid}$host=X$port=X$user=X$pass=X$#END$

═══════════════════════════════════════════════════════════════

 MQTT TOPICS   home/app/out/{uid}   device → browser
               home/app/in/{uid}    browser → device

 PORTS         1883   MQTT TCP (broker)
               8765   Bridge WebSocket (local)
               8080   HTTP file server (local)

═══════════════════════════════════════════════════════════════
```

---

*ESUI v3 — One line. Any device. Any broker.*