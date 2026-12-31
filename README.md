<img src="assets/header.svg" width="100%" alt="Serhat, built from white blocks with five coloured pipes threading through the letters. Construction software, and AI training at micro1.">

I'm Serhat. I build software for construction: routing pipes through 3D building models, preparing drone footage for 3D reconstruction, and reading project schedules. I'm also an AI trainer at [micro1](https://micro1.ai), a Computer Engineering student at İSTÜN, and a student at 42 Istanbul.

### Projects

<table>
  <tr>
    <td width="50%" valign="top">
      <p><a href="https://github.com/serhataydilek/mep-research"><img src="assets/mep-research.svg" width="100%" alt="mep-research: a pipe clashes with a duct, then is rerouted over it"></a></p>
      <p>Routes ducts, pipes and cable trays through building models. It connects all 292 routes in its synthetic benchmark with no conflicts; the previous version left 747. On a real clinic model, duct clashes fell from 768 to 77.<br><br>Python, IFC</p>
    </td>
    <td width="50%" valign="top">
      <p><a href="https://github.com/serhataydilek/construction_video"><img src="assets/video2sfm.svg" width="100%" alt="video2sfm: a drone films a building, which appears as it passes"></a></p>
      <p>Picks the frames worth keeping from drone and inspection video, so COLMAP can rebuild the scene in 3D. It reports why each frame was kept or rejected.<br><br>Python, OpenCV</p>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <p><a href="https://github.com/serhataydilek/xer_parser"><img src="assets/xer_parser.svg" width="100%" alt="xer_parser: a project schedule builds up block by block, with the critical path in red"></a></p>
      <p>Reads Primavera P6 schedules, works out the critical path, and matches activity names in English or Turkish to building elements.<br><br>Python, no dependencies</p>
    </td>
    <td width="50%" valign="top">
      <p><a href="https://github.com/serhataydilek/kafeproje"><img src="assets/kafeproje.svg" width="100%" alt="kafeproje: a steaming cup of coffee"></a></p>
      <p>Helps you find, compare and review cafes in Istanbul.<br><br>Flutter, Supabase, Google Maps</p>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <p><a href="https://github.com/serhataydilek/videototext"><img src="assets/videototext.svg" width="100%" alt="videototext: sound levels moving above lines of text"></a></p>
      <p>Turns a YouTube video into a timestamped transcript and summary, on your own machine.<br><br>TypeScript, whisper.cpp</p>
    </td>
    <td width="50%" valign="top">
      <p><a href="https://github.com/serhataydilek/veil"><img src="assets/veil.svg" width="100%" alt="veil: a message bubble that dissolves"></a></p>
      <p>An early prototype of a private messenger for Android. Encryption isn't in yet.<br><br>Kotlin, Rust</p>
    </td>
  </tr>
</table>

### Open source

- **[vacanza/holidays](https://github.com/vacanza/holidays/pull/4068)**: added Turkish translations for Kosovo's public holidays.
- **[AgenticResourceRegistry](https://github.com/AgenticResourceRegistry/AgenticResourceRegistry/pull/2181)**: made the command-line server log errors it used to hide when closing its log files.

### C, from 42

[push_swap](https://github.com/serhataydilek/push_swap), [ft_printf](https://github.com/serhataydilek/ft_printf) and [get_next_line](https://github.com/serhataydilek/get_next_line)

### Contact

[serhat.aydilek.dev@gmail.com](mailto:serhat.aydilek.dev@gmail.com) or [LinkedIn](https://www.linkedin.com/in/serhat-aydilek-a50873371)

The pipes in the header aren't placed by hand. [`draw_profile.py`](scripts/draw_profile.py) routes them through my name and checks that nothing clashes.
