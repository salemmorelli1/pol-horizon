# Dashboard controls

[Open POL Horizon](https://salemmorelli1.github.io/pol-horizon/) · [Model guide](model.md)

Drag the map to pan. Scroll or pinch to zoom. Right-drag or Shift-drag to rotate and tilt. Click a sector or choose its row. **Focus sector** moves the selected cell to the center. **Reset map** restores the initial camera.

The sector chart uses the vertical scale on its left. Its shaded band covers the 5th–95th percentiles and its orange dashed line marks capacity. The timeline bars along the bottom show the **regional** hourly mean. Click either chart to choose an hour. Cycle the list sort between expected traffic, probability and sector ID.

| Action | Keyboard | Nintendo Switch Pro | Xbox / PlayStation |
| --- | --- | --- | --- |
| Pan | W A S D | Left stick | Left stick |
| Rotate and tilt | Q E and I K | Right stick | Right stick |
| Zoom | + and − | D-pad up and down | D-pad up and down |
| Previous or next hour | ← and → | ZL and ZR | LT and RT / L2 and R2 |
| Previous or next sector | [ and ] | L and R | LB and RB / L1 and R1 |
| Focus sector | F | A | A / Cross |
| Reset camera | R | B | B / Circle |
| Play or pause | Space with map focus | Y | X / Square |
| Switch domain | M | X | Y / Triangle |
| Toggle 2D and 3D | T | Press right stick | R3 |
| Point north | N | Press left stick | L3 |
| Show controls | ? | + | Menu / Options |
| Open controller settings | Open Controls | − | View / Share |
| Close a dialog | Escape | B | B / Circle |

## Set up a controller

1. Connect over Bluetooth or USB. Open the HTTPS site or local server, focus the tab and press and release a button. Both sticks should be at rest. A dot in **Controls** shows the connection.
2. Open **Controls → Controller settings** or press **−**. Check each stick and button against the live indicators. If A and B are reversed, choose **Nintendo Switch Pro** or **Standard**. For raw input, select a binding and press the intended button or move the indicated axis.
3. Rest both sticks and select **Center sticks**. Increase **Dead zone** to suppress residual drift. Preferences stay in this browser for this dashboard. **Restore defaults** clears custom bindings and calibration for the active profile.

D-pad left and right also change sectors. Hold either trigger to repeat hour steps. Opening settings, switching tabs or disconnecting pauses playback. The [browser tests](../scripts/controller_smoke.py) exercise simulated Switch Pro inputs, remapping and reconnects. Hardware mappings depend on the browser and operating system.

Tab to any button and press Enter to activate it. With the hour slider focused, Home and End jump to hours 1 and 72. Playback pauses when the browser tab is hidden. The sector list gives the same underlying forecast as the colored hexagons. In 3D the columns stop growing at about 80 movements per hour to keep labels readable.
