// Every option here changes real behaviour (see where each key is read in the engine/input/media code).
export const CATEGORIES = [
  { id: 'controls', label: 'Controls', items: [
    { key: 'controllerLayout', label: 'Controller Layout', type: 'choice', options: [['auto', 'Automatic'], ['xbox', 'Xbox'], ['ps5', 'PlayStation 5']], desc: 'Button names, artwork and default bindings. Automatic follows the connected controller.' },
    { key: 'touchVisible', label: 'On-Screen Controller', type: 'choice', options: [['auto', 'Touch Devices'], ['on', 'Always'], ['off', 'Hidden']], desc: 'Show the virtual analogue sticks and buttons.' },
    { key: 'touchOpacity', label: 'On-Screen Opacity', type: 'slider', min: 0.2, max: 1, step: 0.05, fmt: v => Math.round(v * 100) + '%', desc: 'Lower values keep more of the footage visible.' },
    { key: 'touchScale', label: 'On-Screen Size', type: 'slider', min: 0.7, max: 1.4, step: 0.05, fmt: v => Math.round(v * 100) + '%', desc: 'Scale of the touch controls.' },
    { key: '_editLayout', label: 'Edit On-Screen Layout', type: 'action', desc: 'Drag controls to new positions. Press Back when finished.' },
    { key: '_resetLayout', label: 'Reset On-Screen Layout', type: 'action', desc: 'Restore default control positions.' },
    { key: 'deadzoneL', label: 'Left Stick Deadzone', type: 'slider', min: 0.05, max: 0.45, step: 0.01, fmt: v => Math.round(v * 100) + '%', desc: 'Character movement. Raise this if your stick drifts.' },
    { key: 'deadzoneR', label: 'Right Stick Deadzone', type: 'slider', min: 0.05, max: 0.45, step: 0.01, fmt: v => Math.round(v * 100) + '%', desc: 'Camera movement deadzone.' },
    { key: 'sensitivityR', label: 'Camera Sensitivity', type: 'slider', min: 0.5, max: 2, step: 0.05, fmt: v => v.toFixed(2) + 'x', desc: 'How far the right stick must travel before a camera move is requested.' },
    { key: 'invertY', label: 'Invert Camera Y', type: 'toggle', desc: 'Invert vertical camera input.' },
    { key: 'vibration', label: 'Vibration', type: 'toggle', desc: 'Controller rumble / device vibration on interactions.' },
  ] },
  { id: 'display', label: 'Display', items: [
    { key: 'brightness', label: 'Brightness Level', type: 'slider', min: 0, max: 30, step: 1, fmt: v => String(v), desc: 'Adjust the value until the symbol is barely visible.' },
    { key: '_fullscreen', label: 'Fullscreen', type: 'action', desc: 'Toggle fullscreen. On phones this also locks landscape where supported.' },
    { key: '_calibrate', label: 'Calibrate Brightness', type: 'action', desc: 'Open the calibration screen.' },
  ] },
  { id: 'graphics', label: 'Video Quality', items: [
    { key: 'quality', label: 'Footage Resolution', type: 'choice', options: [['auto', 'Automatic'], ['v1080', '1080p'], ['v2160', '4K (2160p)']], desc: '4K is used only for clips recorded in 4K; 1080p footage is never upscaled and labelled 4K.' },
    { key: 'adaptiveQuality', label: 'Adaptive Quality', type: 'toggle', desc: 'Drop from 4K to 1080p once if this device drops too many frames. Never switches back and forth.' },
    { key: 'transitionStyle', label: 'Clip Transitions', type: 'choice', options: [['measured', 'Measured'], ['cuts', 'Hard Cuts Only']], desc: 'Measured uses the method chosen by transition analysis (short blends only where scored safe).' },
    { key: 'frameInterpolation', label: 'Frame Interpolation', type: 'choice', options: [['off', 'Off'], ['experimental', 'Experimental']], desc: 'Not implemented in this build: no benchmarked interpolation path yet. Kept Off. See PERFORMANCE.md.' },
  ] },
  { id: 'audio', label: 'Audio', items: [
    { key: 'masterVolume', label: 'Master Volume', type: 'slider', min: 0, max: 1, step: 0.05, fmt: v => Math.round(v * 10), desc: 'Overall output level.' },
    { key: 'uiVolume', label: 'Interface Sounds', type: 'slider', min: 0, max: 1, step: 0.05, fmt: v => Math.round(v * 10), desc: 'Menu navigation and prompt sounds.' },
    { key: 'dialogueVolume', label: 'Dialogue', type: 'slider', min: 0, max: 1, step: 0.05, fmt: v => Math.round(v * 10), desc: 'The current footage library contains no audio tracks; this layer activates when audio is ingested.' },
    { key: 'ambienceVolume', label: 'Ambience', type: 'slider', min: 0, max: 1, step: 0.05, fmt: v => Math.round(v * 10), desc: 'Continuous environment layer (inactive until audio assets exist).' },
    { key: 'musicVolume', label: 'Music', type: 'slider', min: 0, max: 1, step: 0.05, fmt: v => Math.round(v * 10), desc: 'Score layer (inactive until audio assets exist).' },
    { key: 'effectsVolume', label: 'Effects', type: 'slider', min: 0, max: 1, step: 0.05, fmt: v => Math.round(v * 10), desc: 'Footsteps / movement / interaction sounds (inactive until audio assets exist).' },
    { key: 'muteAll', label: 'Mute All', type: 'toggle', desc: 'Silence every layer.' },
  ] },
  { id: 'access', label: 'Accessibility', items: [
    { key: 'textScale', label: 'Interface Text Size', type: 'slider', min: 0.85, max: 1.5, step: 0.05, fmt: v => Math.round(v * 100) + '%', desc: 'Scales menus, prompts and HUD text.' },
    { key: 'highContrast', label: 'High Contrast Interface', type: 'toggle', desc: 'Stronger panel backgrounds and focus outlines.' },
    { key: 'reduceMotion', label: 'Reduce Motion', type: 'toggle', desc: 'Removes interface animation and blends.' },
  ] },
  { id: 'performance', label: 'Performance', items: [
    { key: 'downloadMode', label: 'Download Mode', type: 'choice', options: [['stream', 'Streaming'], ['scene', 'Scene Download'], ['full', 'Full Library']], desc: 'Streaming fetches only the current and likely next clips. Use Downloads to store scenes offline.' },
    { key: 'cacheLimitMB', label: 'Streaming Cache Limit', type: 'slider', min: 100, max: 2000, step: 50, fmt: v => v + ' MB', desc: 'Least-recently-used clips are evicted above this size (offline downloads are pinned).' },
    { key: '_downloads', label: 'Downloads & Storage', type: 'action', desc: 'See sizes, available storage, and download scenes for offline play.' },
    { key: 'showDiagnostics', label: 'Diagnostics Overlay', type: 'toggle', desc: 'Live engine state, latency, dropped frames and preload queue.' },
    { key: 'devUnsupportedToasts', label: 'Report Missing Footage', type: 'toggle', desc: 'Show a notice when an input has no recorded footage in the current state.' },
    { key: '_browser', label: 'Open Asset Browser', type: 'action', desc: 'Footage library, analysis, transitions and coverage dashboard.' },
  ] },
];
