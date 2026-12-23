// Decodes camera views off the main thread, so a fast turn never stalls the controls.
let packs = {};
onmessage = async ({ data }) => {
  if (data.packs) { packs = data.packs; return; }
  const { id, pack, a, b } = data;
  try { const bmp = await createImageBitmap(packs[pack].slice(a, b, 'image/jpeg')); postMessage({ id, bmp }, [bmp]); }
  catch (e) { postMessage({ id, error: String(e) }); }
};
