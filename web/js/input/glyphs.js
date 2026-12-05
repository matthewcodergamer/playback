// Button naming/artwork per controller family. Gameplay logic only ever sees physical button ids
// (W3C "standard" gamepad indices); layouts only change labels, artwork and default bindings.
export const BTN = { SOUTH: 0, EAST: 1, WEST: 2, NORTH: 3, LB: 4, RB: 5, LT: 6, RT: 7, VIEW: 8, MENU: 9, LS: 10, RS: 11,
  UP: 12, DOWN: 13, LEFT: 14, RIGHT: 15, HOME: 16 };

export const LAYOUTS = {
  xbox: {
    name: 'Xbox',
    label: { [BTN.SOUTH]: 'A', [BTN.EAST]: 'B', [BTN.WEST]: 'X', [BTN.NORTH]: 'Y', [BTN.LB]: 'LB', [BTN.RB]: 'RB', [BTN.LT]: 'LT',
      [BTN.RT]: 'RT', [BTN.LS]: 'LS', [BTN.RS]: 'RS', [BTN.VIEW]: 'View', [BTN.MENU]: 'Menu' },
    color: { [BTN.SOUTH]: '#7fd46b', [BTN.EAST]: '#f0757a', [BTN.WEST]: '#6cb6ff', [BTN.NORTH]: '#f2d45c' },
    // Default semantic bindings (configurable). The brief asks for "X = interact" on the Xbox layout.
    bind: { INTERACT: BTN.WEST, CONFIRM: BTN.SOUTH, CANCEL: BTN.EAST, SECONDARY: BTN.NORTH, CONTEXT: BTN.SOUTH,
            PAUSE: BTN.MENU, DIAG: BTN.VIEW, RESET_CAM: BTN.RS },
  },
  ps5: {
    name: 'PlayStation 5',
    label: { [BTN.SOUTH]: 'Cross', [BTN.EAST]: 'Circle', [BTN.WEST]: 'Square', [BTN.NORTH]: 'Triangle', [BTN.LB]: 'L1', [BTN.RB]: 'R1',
      [BTN.LT]: 'L2', [BTN.RT]: 'R2', [BTN.LS]: 'L3', [BTN.RS]: 'R3', [BTN.VIEW]: 'Create', [BTN.MENU]: 'Options' },
    color: { [BTN.SOUTH]: '#8ab4ff', [BTN.EAST]: '#ff7b86', [BTN.WEST]: '#f49be0', [BTN.NORTH]: '#57d6b0' },
    // "X/Cross to interact": Cross is the PlayStation interact/confirm button.
    bind: { INTERACT: BTN.SOUTH, CONFIRM: BTN.SOUTH, CANCEL: BTN.EAST, SECONDARY: BTN.NORTH, CONTEXT: BTN.WEST,
            PAUSE: BTN.MENU, DIAG: BTN.VIEW, RESET_CAM: BTN.RS },
  },
};

const SHAPES = {
  Cross: '<path d="M7 7l10 10M17 7L7 17" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/>',
  Circle: '<circle cx="12" cy="12" r="5.2" fill="none" stroke="currentColor" stroke-width="2.2"/>',
  Square: '<rect x="7" y="7" width="10" height="10" rx="1" fill="none" stroke="currentColor" stroke-width="2.2"/>',
  Triangle: '<path d="M12 6.5l6 10.5H6z" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linejoin="round"/>',
};

// Inline glyph markup used in prompts ("CONTINUE (x)") — drawn here, no third-party artwork.
export function glyph(layoutKey, btn, { size = 22 } = {}) {
  const L = LAYOUTS[layoutKey] || LAYOUTS.xbox; const label = L.label[btn] ?? '?';
  const col = L.color[btn];
  if (SHAPES[label]) {
    return `<svg class="glyph" width="${size}" height="${size}" viewBox="0 0 24 24" style="color:${col || 'currentColor'}" aria-label="${label}"><circle cx="12" cy="12" r="11" fill="rgba(0,0,0,.55)" stroke="currentColor" stroke-opacity=".9" stroke-width="1.4"/>${SHAPES[label]}</svg>`;
  }
  const round = label.length === 1;
  return `<span class="glyph ${round ? 'round' : 'pill'}" style="${col ? `color:${col};` : ''}--gs:${size}px" aria-label="${label}">${label}</span>`;
}

export function keyGlyph(key) { return `<span class="glyph key">${key}</span>`; }
