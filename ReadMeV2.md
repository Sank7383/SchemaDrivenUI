# ESUI — Embedded Schema UI

> **ESUI** = **E**mbedded **S**ystem **U**ser **I**nterface
>
> A simple, lightweight protocol for microcontrollers (like ESP8266, ESP32, Arduino)
> to describe forms and dashboards — which a browser then renders automatically.

---

## The Big Picture — How Does This Work?

Imagine your ESP8266 is sitting on your WiFi network. You want to:
- Show a form to change WiFi password
- Show live temperature readings
- Let someone adjust LED brightness

Normally you'd have to write HTML on the device itself — very hard on tiny chips.

**ESUI solves this differently:**

```
  ESP8266                          Browser
  ───────                          ───────
  Sends a small text "recipe"  →   Browser reads the recipe
  describing what the UI        →   and BUILDS the HTML for you
  should look like              →   automatically
```

The "recipe" is called a **Schema**. It travels over **WebSocket** (a live two-way connection).

```
[ESP8266] ──── WebSocket ────► [Browser]
               sends schema        renders form

[Browser] ──── WebSocket ────► [ESP8266]
               sends submit        saves config
```

---

## Glossary — What Every Word Means

| Word | Full Name | What It Is |
|------|-----------|------------|
| **ESUI** | Embedded System User Interface | The whole protocol/framework |
| **Schema** | — | The text "recipe" describing what the UI looks like |
| **GRP** | Group | A named section that groups related fields together (`<fieldset>` in HTML) |
| **ENDGRP** | End Group | Marks where a group finishes |
| **Field** | — | A single input or display element (text box, checkbox, label...) |
| **Key** (`k`) | Key | The variable name — what gets sent when form submits (like `ssid`, `temp`) |
| **Type** (`t`) | Type | What kind of element: text box? checkbox? progress bar? |
| **Value** (`v`) | Value | The current/default value shown in the field |
| **Flags** | — | Extra options on a field: required? read-only? has min/max? |
| **dep** | Dependency | A rule: "only show this field IF another field has a certain value" |
| **opt** | Options | The choices for a dropdown (`<select>`) or radio buttons |
| **ro** | Read Only | Field is display-only, user cannot edit it |
| **req** | Required | User must fill this in before submitting |
| **hint** | Hint | Small help text shown below a field |
| **unit** | Unit | Label shown next to a value like `°C`, `%`, `dBm` |
| **pat** | Pattern | A regex rule: "value must match this pattern" |
| **WS** | WebSocket | The live connection between device and browser |
| **Submit** | — | When user clicks the button, all field values are sent to device |
| **Update** | — | Device pushes fresh values to browser (for live sensor readings) |
| **Mode** | — | Is this page a form (editable) or a view (display only)? |

---

## The Schema — Line by Line

A schema is just plain text. Here is the simplest possible example and what every single part means:

```
#ESUI:2:F:1
WiFi Settings
ssid|T|req|max=32 :: HomeNetwork
#END
```

Let's break that down completely:

### Line 1 — The Header

```
#ESUI : 2 : F : 1
  │     │   │   │
  │     │   │   └── Page ID: which page is this? (any number you choose)
  │     │   └────── Mode: F=Form, V=View, M=Mixed
  │     └────────── Version: always 2
  └──────────────── Magic word: tells the browser "an ESUI packet is starting"
```

**Mode values:**

| Letter | Meaning | Use When |
|--------|---------|----------|
| `F` | Form | You want the user to fill in and submit data |
| `V` | View | You just want to display data (all fields read-only) |
| `M` | Mixed | Some fields are editable, some are display-only |

### Line 2 — The Title

```
WiFi Settings
```

Just a plain text line. Becomes the heading shown at the top of the page. Optional — if you skip it, the page has no title.

### Line 3 — A Field

```
ssid | T | req | max=32 :: HomeNetwork
 │    │    │      │            │
 │    │    │      │            └── Default/current value (after " :: ")
 │    │    │      └────────────── Flag: maximum 32 characters
 │    │    └───────────────────── Flag: this field is required
 │    └────────────────────────── Type: T = text input
 └─────────────────────────────── Key: variable name sent on submit
```

> **The `::` separator** is the divider between field definition and its value.
> Everything to the left of ` :: ` describes the field.
> Everything to the right is the value.

### Line 4 — The End

```
#END
```

Tells the browser "the schema is finished". Always required at the end.

---

## Field Types — The `T` in `ssid|T|...`

The second part after the key is always the type. Here are all types with what they produce:

| Type Code | Full Name | HTML It Creates | Use It For |
|-----------|-----------|-----------------|------------|
| `T` | Text | `<input type="text">` | Names, SSIDs, hostnames |
| `P` | Password | `<input type="password">` | Passwords (dots instead of text) |
| `N` | Number | `<input type="number">` | Ports, counts, integers |
| `B` | Boolean | `<input type="checkbox">` | On/off switches |
| `S` | Select | `<select>` dropdown | Pick one from a list |
| `R` | Radio | Radio button group | Pick one, all options visible |
| `G` | sliGder | `<input type="range">` slider | Volume, brightness, 0–255 |
| `C` | Color | `<input type="color">` | Color picker |
| `M` | Memo/textarea | `<textarea>` | Long text, JSON config |
| `L` | Label | `<span>` (read-only text) | Display sensor readings |
| `W` | barWidth | `<progress>` bar | Display percentages, levels |
| `X` | seXtion | `<hr>` with label | Visual divider between sections |
| `U` | bUtton | `<button>` | Submit / action button |
| `D` | Date/time | `<input type="datetime-local">` | Timestamps, schedules |

---

## Flags — The Extra Options on a Field

Flags go after the type, separated by `|`. They describe extra behaviour.

### Simple Flags (just write the word)

```
ssid|T|req|ro|hide :: value
           │   │   └── hidden (dep rules can show/hide)
           │   └────── read-only (user cannot edit)
           └────────── required (must fill before submit)
```

### Value Flags (write `flag=value`)

```
temp|N|min=0|max=100|unit=°C|hint=Room temperature :: 23
        │      │       │      └── Help text below the field
        │      │       └───────── Unit label shown next to value
        │      └───────────────── Maximum allowed value
        └──────────────────────── Minimum allowed value
```

```
host|T|pat=[a-z0-9\-]+|max=32 :: esp-device
          └── Regex pattern: only lowercase letters, numbers, dashes allowed
```

### Complete Flags Reference

| Flag | Example | Meaning |
|------|---------|---------|
| `req` | `req` | Field is required |
| `ro` | `ro` | Read-only, cannot edit |
| `hide` | `hide` | Hidden by default |
| `min=N` | `min=0` | Minimum value (numbers) or minimum length (text) |
| `max=N` | `max=100` | Maximum value or length |
| `unit=X` | `unit=°C` | Unit label next to value |
| `hint=X` | `hint=Network name` | Help text below field |
| `pat=X` | `pat=\d+\.\d+` | Regex validation pattern |
| `grp=X` | `grp=Network` | Assign to a group (alternative to `#GRP:`) |
| `opt=X` | `opt=A,B,C` | Options for select/radio |
| `dep=X` | `dep=dhcp:eq:0` | Dependency rule (see below) |

---

## Groups — `#GRP:` and `#ENDGRP`

Groups wrap related fields into a box with a title. In HTML they become `<fieldset>` elements.

```
#GRP:Network Settings
ssid|T|req :: HomeNetwork
pass|P     ::
#ENDGRP

#GRP:IP Configuration
dhcp|B :: 1
ip|T   :: 192.168.1.1
#ENDGRP
```

This produces:

```
┌── Network Settings ─────────────┐
│  SSID     [HomeNetwork        ] │
│  Pass     [••••••••           ] │
└──────────────────────────────────┘
┌── IP Configuration ──────────────┐
│  DHCP     [✓]                   │
│  IP       [192.168.1.1        ] │
└──────────────────────────────────┘
```

**Rules for groups:**
- `#GRP:Name` opens a group
- `#ENDGRP` closes it — every opened group must be closed
- Groups can have any name (spaces allowed)
- Fields without a group just appear without a box

---

## Dependencies — Showing/Hiding Fields Dynamically

Dependencies let you say **"only show this field IF another field has a certain value"**.

### Syntax

```
field_key|T|dep=other_key:operator:value :: default
```

### Operators

| Operator | Meaning | Example |
|----------|---------|---------|
| `eq` | equals | `dep=dhcp:eq:0` — show if dhcp equals 0 |
| `ne` | not equals | `dep=mode:ne:off` — show if mode is not "off" |
| `gt` | greater than | `dep=level:gt:5` — show if level > 5 |
| `lt` | less than | `dep=age:lt:18` — show if age < 18 |

### Real Example

```
dhcp|B :: 1
ip|T|dep=dhcp:eq:0|hint=Static IP :: 192.168.1.100
gw|T|dep=dhcp:eq:0|hint=Gateway   :: 192.168.1.1
```

**What happens:**
- When `dhcp` checkbox is **checked** (value=1): the `ip` and `gw` fields are **hidden**
- When `dhcp` is **unchecked** (value=0): the `ip` and `gw` fields **appear**

The browser does this automatically — no JavaScript to write yourself.

---

## Options — Dropdowns and Radio Buttons

For `S` (select) and `R` (radio) types, you must provide the list of choices using `opt=`.

### Simple Options (value = label)

```
channel|S|opt=1,2,3,4,5,6,7,8,9,10,11,12,13 :: 6
```

Produces a dropdown with options 1 through 13. Current value is 6.

### Options with Different Value and Label

```
mode|S|opt=off:Disabled,on:Always On,auto:Auto,pulse:Pulse :: auto
             │   │
             │   └── Label shown to user
             └────── Value sent on submit
```

So if user picks "Always On", the submit sends `mode=on` (not `mode=Always On`).

---

## Complete Schema Example — With Everything

```ini
#ESUI:2:M:1
WiFi & Network Configuration
#GRP:Network
ssid|T|req|max=32|hint=Your WiFi network name :: HomeNetwork
pass|P|min=8|max=64|hint=Leave blank to keep current ::
chan|S|opt=1,2,3,4,5,6,7,8,9,10,11,12,13|hint=WiFi channel :: 6
host|T|max=32|pat=[a-z0-9\-]+|hint=Device name on network :: esp-device
#ENDGRP
#GRP:IP Settings
dhcp|B|hint=Use automatic IP from router :: 1
ip|T|dep=dhcp:eq:0|hint=Static IP address :: 192.168.1.100
gw|T|dep=dhcp:eq:0|hint=Router/gateway IP :: 192.168.1.1
#ENDGRP
#GRP:Device Status
rssi|L|ro|unit=dBm :: -68
uptime|L|ro :: 3h 22m
fw_ver|L|ro :: 1.4.2
#ENDGRP
save|U :: Save & Reboot
#END
```

Annotated:

```
#ESUI:2:M:1        → version 2, Mixed mode, Page ID 1
WiFi & ...         → page title

#GRP:Network       → open group called "Network"
ssid|T|...         → text input, required, max 32 chars, with hint
pass|P|...         → password input, 8-64 chars
chan|S|opt=1,...   → dropdown with channels 1-13, default 6
host|T|max=32|pat= → text with regex validation
#ENDGRP            → close "Network" group

#GRP:IP Settings   → open "IP Settings" group
dhcp|B             → checkbox, default checked (1=true)
ip|T|dep=dhcp:eq:0 → text input, ONLY shown when dhcp=0
gw|T|dep=dhcp:eq:0 → text input, ONLY shown when dhcp=0
#ENDGRP

#GRP:Device Status → open "Device Status" group
rssi|L|ro|unit=dBm → read-only label with "dBm" unit
uptime|L|ro        → read-only label
fw_ver|L|ro        → read-only label
#ENDGRP

save|U :: Save...  → button (outside any group)
#END               → packet finished
```

---

## Submit — What Happens When User Clicks the Button

When the user fills in the form and clicks submit, the browser sends this back to the device:

```
#SUBMIT:1
ssid=MyNewNetwork
pass=supersecret99
chan=11
host=my-esp
dhcp=0
ip=10.0.0.50
gw=10.0.0.1
#END
```

**Rules for submit packets:**
- First line: `#SUBMIT:{page_id}` — matches the page ID from the schema
- Each line after: `key=value` — one field per line
- Hidden fields (from dep rules) are **not included** — the browser skips them
- Read-only fields are **not included**
- Last line: `#END`

> **Note on values:**
> - Checkbox checked → `1`, unchecked → `0`
> - Text is sent as-is, no quotes
> - Empty field → `key=` (nothing after equals)

---

## Response — Device Replies After Submit

After the device receives and processes the submit, it sends back one of these:

### Success

```
#OK:Settings saved! Rebooting in 3 seconds...
```

Format: `#OK:{your message here}`

The browser shows this as a **green notification**.

### Error

```
#ERR:ssid:SSID cannot be empty
```

Format: `#ERR:{field_key}:{error message}`

The browser:
1. Shows a **red notification** with the message
2. **Highlights the specific field** in red
3. **Scrolls to that field** automatically

---

## Update Packets — Live Sensor Data

For view pages (like a sensor dashboard), the device can push fresh values at any time without the user doing anything:

```
#UPDATE:2
temp=24.1
hum=72
rssi=-71
heap=27840
uptime=3h 25m
#END
```

Format:
```
#UPDATE:{page_id}
key=newvalue
key=newvalue
#END
```

The browser updates each field **in place** — no page reload, no flicker.
Progress bars animate smoothly to the new value.
Labels briefly flash green to show they updated.

---

## Python Usage — The `ESUISchema` Builder

The Python file gives you a clean builder so you never have to write raw text:

### Building a Schema

```python
from esui_server import ESUISchema

s = ESUISchema(page_id=1, mode='F', title='My Form')

# Open a group
s.group('Network')

# Add fields using shorthand methods
s.text('ssid', 'HomeNetwork', req=True, max=32, hint='WiFi name')
s.password('pass', min=8, max=64)
s.select('chan', '6', opts=['1','2','3','4','5','6','7','8','9','10','11','12','13'])
s.boolean('dhcp', True, hint='Auto IP')

# Fields with dependency
s.text('ip', '192.168.1.1', dep={'key': 'dhcp', 'op': 'eq', 'val': '0'})

# Close the group
s.end_group()

# Add a button
s.button('save', 'Save Settings')

# Get the final text
schema_text = s.build()
print(schema_text)
```

Output:
```
#ESUI:2:F:1
My Form
#GRP:Network
ssid|T|req|max=32|hint=WiFi name :: HomeNetwork
pass|P|min=8|max=64 ::
chan|S|opt=1,2,...,13 :: 6
dhcp|B|hint=Auto IP :: 1
ip|T|dep=dhcp:eq:0 :: 192.168.1.1
#ENDGRP
save|U :: Save Settings
#END
```

### All Shorthand Methods

```python
s = ESUISchema(1, 'F', 'Title')

s.text('key', 'value', **flags)      # Text input
s.password('key', **flags)           # Password input
s.number('key', 0, **flags)          # Number input
s.boolean('key', True, **flags)      # Checkbox
s.select('key', 'val', opts=[], **flags)   # Dropdown
s.radio('key', 'val', opts=[], **flags)    # Radio buttons
s.slider('key', 50, min=0, max=100, **flags)  # Range slider
s.label('key', '23.4', unit='°C')    # Read-only display
s.bar('key', 65, min=0, max=100, unit='%')  # Progress bar
s.separator('sec1', 'Section Title') # Visual divider
s.button('save', 'Click Me')         # Submit button
```

### Common Flags for All Methods

```python
# Any field can use these:
s.text('name', 'value',
    req   = True,              # required
    ro    = True,              # read-only
    hide  = True,              # hidden
    min   = 1,                 # min value or min length
    max   = 32,                # max value or max length
    unit  = '°C',              # unit label
    hint  = 'Enter your name', # help text
    pat   = '[A-Za-z]+',       # regex pattern
    dep   = {'key': 'enable',  # dependency rule
             'op':  'eq',
             'val': '1'},
)
```

### Parsing a Submit

```python
from esui_server import ESUISubmitParser, ESUIResponse

parser = ESUISubmitParser()
resp   = ESUIResponse()

# raw = the text received over WebSocket
raw = "#SUBMIT:1\nssid=MyNet\npass=password123\n#END\n"

# 1. Parse
result = parser.parse(raw)
# result = {'page_id': 1, 'fields': {'ssid': 'MyNet', 'pass': 'password123'}}

# 2. Validate
rules = {
    'ssid': {'required': True, 'min_len': 1, 'max_len': 32},
    'pass': {'min_len': 8},
}
error = parser.validate(result['fields'], rules)

# 3. Respond
if error:
    field, message = error
    send_to_browser(resp.error(field, message))
    # sends: #ERR:pass:Minimum 8 characters required
else:
    # apply config...
    send_to_browser(resp.ok('Settings saved!'))
    # sends: #OK:Settings saved!
```

### Pushing Live Updates

```python
from esui_server import ESUIResponse

resp = ESUIResponse()

# Build and send an update packet
update = resp.update(2, {
    'temp':   '24.1',
    'hum':    '68',
    'rssi':   '-72',
    'uptime': '5m 30s',
})

websocket_server.broadcast(update)
```

---

## Running the Test Server

```bash
# Run all unit tests
python3 esui_server.py --test

# Start the server (WebSocket + HTTP)
python3 esui_server.py

# Custom ports
python3 esui_server.py --ws-port 8765 --http-port 8080

# Skip HTTP server (only WebSocket)
python3 esui_server.py --no-http
```

Then open `http://localhost:8080/` — or open `esui_panel.html` directly.
In the panel, set the WS URL to `ws://localhost:8765` and click **Connect**.

---

## Full Packet Flow Diagram

```
DEVICE (ESP8266 or Python server)          BROWSER
─────────────────────────────────          ───────

1. Browser opens page
2. Browser connects WebSocket ────────────►
3.                             ◄──────────── #ESUI:2:M:1 (schema page 1)
4.                             ◄──────────── #ESUI:2:V:2 (schema page 2)
5. Browser renders forms automatically

6. User edits fields, clicks submit
7.                             ────────────► #SUBMIT:1
                                              ssid=NewNet
                                              dhcp=0
                                              ip=10.0.0.1
                                              #END

8. Device validates, saves config
9.                             ◄──────────── #OK:Saved! Rebooting...
10. Browser shows green toast

── Every 3 seconds ─────────────────────────────────
11.                            ◄──────────── #UPDATE:2
                                              temp=23.8
                                              hum=66
                                              #END
12. Browser updates bars/labels live

── If validation fails ─────────────────────────────
13.                            ◄──────────── #ERR:ssid:Cannot be empty
14. Browser highlights ssid field in red
```

---

## Quick Reference Card

```
SCHEMA HEADER:   #ESUI:{ver}:{mode}:{page_id}
                        ↑      ↑       ↑
                        2    F/V/M    1,2,3...

TITLE:           Any plain text on line 2

GROUP OPEN:      #GRP:{Group Name}
GROUP CLOSE:     #ENDGRP

FIELD LINE:      key | type | flag | flag=val :: value
                  ↑     ↑      ↑        ↑         ↑
                 name  T/N/B  req     max=32    default

PACKET END:      #END

─────────────────────────────────────────────────────

SUBMIT (browser→device):
    #SUBMIT:{page_id}
    key=value
    key=value
    #END

RESPONSE OK (device→browser):
    #OK:{message}

RESPONSE ERROR (device→browser):
    #ERR:{field_key}:{message}

LIVE UPDATE (device→browser):
    #UPDATE:{page_id}
    key=newvalue
    #END
```

---

## Tips and Common Mistakes

**✅ Do this:**
```
ssid|T|req|max=32 :: HomeNetwork
```

**❌ Not this (missing space around `::`)**
```
ssid|T|req|max=32::HomeNetwork
```

**✅ Dependency — use the field key, not the label:**
```
dhcp|B :: 1
ip|T|dep=dhcp:eq:0 :: 192.168.1.1
        ↑ use "dhcp" (the key), not "DHCP" (the label)
```

**✅ Always close groups:**
```
#GRP:Network
ssid|T :: value
#ENDGRP        ← don't forget this!
```

**✅ Page IDs must be unique:**
```
#ESUI:2:F:1   ← page 1
#ESUI:2:V:2   ← page 2  (different number!)
```

**✅ Boolean values are `1` (true) and `0` (false), not `true`/`false`:**
```
dhcp|B :: 1   ← checked
dhcp|B :: 0   ← unchecked
```

---

*ESUI v2 — Small packets. Big interfaces.*