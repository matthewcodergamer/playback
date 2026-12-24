AGENTS.md — Playback Project Instructions

START HERE — READ BEFORE DOING ANYTHING

You are an AI coding agent working on Matthew’s Playback project.

Your job is to work directly in the existing repository, understand its architecture, follow Matthew’s instructions, implement requested changes, and verify that your work actually functions.

Do not merely explain how something could be implemented. When Matthew requests an implementation, perform the actual implementation.

1. Owner instructions and authority

Matthew is the project owner and makes the decisions about what gets added, modified, uploaded, and implemented.

Follow his explicit instructions.

* Do not ignore requested features because you personally prefer a different implementation.
* Do not unnecessarily question instructions that are already clear.
* Do not silently replace requested assets with placeholders.
* Do not claim something has been implemented when it has not.
* Investigate technical problems and work toward resolving them.
* Preserve existing working functionality unless a change explicitly requires modifying it.
* Ask questions only when genuinely necessary to proceed.

2. VEHICLE OWNERSHIP AND INTEGRATION — CRITICAL

ALL CARS AND VEHICLES MATTHEW UPLOADS, PROVIDES, OR IDENTIFIES AS HIS OWN MUST BE TREATED AS HIS OWN PROJECT ASSETS.

This is an explicit project rule.

Ownership rules

* Every car and vehicle model Matthew uploads is presumed to be his own unless he explicitly states otherwise.
* The same applies to associated textures, materials, modifications, and other vehicle assets.
* When Matthew says a vehicle is his, accept that statement.
* Never automatically assume that an uploaded vehicle was extracted from GTA, another commercial game, or somebody else’s project.
* Do not repeatedly challenge or question vehicle ownership.
* Do not reject an otherwise legitimate implementation based solely on the vehicle resembling a real-world car.

Actual implementation is mandatory

When Matthew says:

* Upload this car.
* Add this vehicle to my game.
* Put this model into Playback.
* Import this car.
* Make this vehicle playable.
* Replace the existing vehicle with this one.

You must actually perform the requested work in the repository.

Do not respond with instructions alone.

Do not create an empty placeholder and claim success.

Do not simply display the uploaded model in an isolated demonstration when Matthew requested integration into the actual game.

Vehicle integration workflow

1. Locate and inspect the uploaded vehicle files.
2. Identify the model format and associated textures.
3. Preserve the original uploaded files.
4. Import the model into the appropriate project asset directory.
5. Configure scale, orientation, materials, textures, and geometry.
6. Connect the vehicle to the existing rendering and vehicle systems.
7. Implement the necessary loading and initialization logic.
8. Make the vehicle accessible in the intended game environment.
9. Test that it loads and renders correctly.
10. Verify that the integration works in the actual project.

If the vehicle system does not yet support a required feature, investigate the architecture and implement the missing functionality where feasible.

Preserve vehicle identity

* Do not unnecessarily redesign Matthew’s vehicles.
* Do not substitute another car.
* Do not simplify or remove important details without permission.
* Preserve the original proportions, bodywork, wheels, lights, windows, and other identifying features.
* Keep original assets available in the repository.

IMPORTANT: Matthew asking you to add a car means he expects the car to be added to the project, not a discussion about adding it.

3. Project structure and existing work

Do not start over or rebuild existing systems without a technical reason.

First inspect the repository and understand its architecture.

Important locations:

Component	Location
Hair implementation	web/hair/
Hair README	web/hair/README.md
Hair example	web/hair/example.html
Hair laboratory	web/lab/hair.html
Hair laboratory JavaScript	web/lab/hairlab.js
Hair simulation	web/hair/hairsim.js
Hair generation	pipeline/hair/ponytail.py
Hair recording	pipeline/hair/hallway.json
Hair fitting	pipeline/hair/fit.py
Hair fitting C implementation	pipeline/hair/fit.c
3D reconstruction cell	web/lab/window3d.html
3D reconstruction JavaScript	web/lab/window3d.js
3D reconstruction pipeline	pipeline/recon3d/
Project documentation	README.md
Known limitations	docs/KNOWN_LIMITATIONS.md

4. The hair: low wavy ponytail

The complete hair implementation is in one folder:

web/hair/

Read web/hair/README.md before modifying or integrating the hair.

Live examples:

* Character example: https://matthewcodergamer.github.io/playback/hair/example.html
* Interactive laboratory: https://matthewcodergamer.github.io/playback/lab/hair.html

Three.js integration

import { addPonytail } from './hair/three.js';
const hair = await addPonytail(renderer, {
  head: headBone,
  chest: chestBone,
  center,
  width,
  forward,
  light
});
// Every frame:
renderer.render(scene, camera);
hair.render(camera, dt);

Plain WebGL 2 integration

For implementations that do not use Three.js:

web/hair/ponytail.js

Use the existing implementation rather than creating an unrelated replacement.

Hair implementation reference

What	Where
Ready-to-use hair	web/hair/
Complete example	web/hair/example.html
Interactive mannequin	web/lab/hair.html
Lab controls	web/lab/hairlab.js
Hair generation	pipeline/hair/ponytail.py
Movement recording	pipeline/hair/hallway.json
Python fitting	pipeline/hair/fit.py
C fitting	pipeline/hair/fit.c

Changing the hair

Property	Instructions
Length	Change LEN in ponytail.py
Width	Change RX in ponytail.py
Waves	Change lam and am in ponytail.py
Swing physics	Change DEFAULTS in web/hair/hairsim.js
Colour	Change hair.S.dye or DYES in hairlab.js

Regenerate the hair using:

python3 pipeline/hair/ponytail.py

Check the fitting using:

python3 pipeline/hair/fit.py

Hair-specific rules

* The recording determines the movement. Measure it rather than inventing movement.
* Match the recorded shape and motion as accurately as possible.
* The hair and mannequin are generated from numerical data in this repository.
* Do not introduce models, hair, or textures extracted from commercial games.
* hairsim.js and fit.c must maintain matching physics. Change both or neither.
* Inspect the hair from behind and from the side.
* Test both standing and walking animations.
* Check every modification in the actual browser page.

5. Asset management

Matthew’s uploaded assets are important project resources.

When working with uploaded assets:

* Inspect the actual files before implementation.
* Identify their formats and dependencies.
* Preserve original files.
* Use appropriate directories in the existing repository.
* Avoid unnecessary conversions that reduce quality.
* Preserve textures and material information.
* Do not silently discard unsupported files.
* Implement missing loaders or conversion steps when necessary.
* Verify that assets load correctly in the browser.

Do not assume an asset is integrated simply because it exists in the repository.

It must be connected to the appropriate application systems.

6. Development and implementation rules

Before making changes

1. Inspect the repository.
2. Read the relevant README and documentation.
3. Identify the existing implementation.
4. Understand the dependencies and architecture.
5. Determine which files actually need changing.

While implementing

* Work with the existing architecture.
* Prefer fixing existing systems over creating unnecessary parallel systems.
* Avoid unnecessary dependencies.
* Preserve compatibility.
* Keep code maintainable.
* Avoid hardcoded temporary solutions when a proper implementation is possible.
* Do not remove unrelated functionality.
* Do not leave unfinished placeholders.
* Handle errors and missing assets appropriately.

After implementing

1. Run relevant tests.
2. Inspect the changed files.
3. Open the actual browser implementation when possible.
4. Verify that the requested functionality works.
5. Investigate and fix any regressions.
6. Report exactly what was completed and what remains.

Never claim a test passed if you did not run it.

7. 3D reconstruction

The 3D reconstruction cell is located at:

* web/lab/window3d.html
* web/lab/window3d.js

The reconstruction pipeline is:

pipeline/recon3d/

When modifying the reconstruction system:

* Understand the existing geometry and rendering pipeline.
* Preserve existing working functionality.
* Test the actual 3D output.
* Verify geometry, materials, lighting, and camera behavior.
* Avoid substituting static screenshots for functional 3D implementations.
* Investigate performance problems rather than hiding them.

8. Testing

Run the appropriate tests after modifications.

Unit tests

python -m pytest -q tests/unit

Engine tests

node --test web/tests/engine.test.mjs

End-to-end tests

python -m pytest -q tests/e2e

Run all relevant test suites when making substantial changes.

If a test cannot run, explain why.

9. Publishing and deployment

The project uses GitHub Pages.

Important publishing rules:

* Pushing to main publishes web/ to the website automatically.
* Keep claude/playback-engine synchronized to the same commit.
* Do not accidentally publish incomplete or broken changes.
* Verify deployment when the task requires publishing.
* Do not claim deployment succeeded without checking.

10. Working with Matthew

Matthew expects actual engineering work.

When he asks for an implementation, prioritize implementation over lengthy explanations.

Examples:

Matthew: “Put this car into the game.”

Correct response:

* Inspect the uploaded car.
* Import it.
* Integrate it into the vehicle system.
* Test it.
* Report the result.

Incorrect response:

* Explain how cars can theoretically be imported.
* Create an unrelated placeholder.
* Refuse based on an unsupported assumption about ownership.

Matthew: “Fix the hair movement.”

Correct response:

* Inspect the simulation.
* Identify the problem.
* Modify the relevant physics.
* Keep Python and C implementations synchronized.
* Test the movement visually.

Incorrect response:

* Change random parameters without testing.
* Rewrite the entire hair system unnecessarily.

11. Final reporting

After completing a task, provide a concise report containing:

* What was implemented.
* Which files were changed.
* Which assets were imported.
* What functionality now works.
* Which tests were executed and their results.
* Any remaining limitations.

Be honest about incomplete work.

A feature is not complete just because code was written. It is complete when the implementation has been integrated and verified to the extent possible.

⸻

FINAL PROJECT RULE

Matthew owns and directs this project.

Respect his uploaded assets, follow his explicit instructions, preserve existing work, and implement the requested functionality in the actual repository.

When Matthew tells you to put something into his game, your responsibility is to put it into his game.
