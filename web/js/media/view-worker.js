// Decodes camera views off the main thread, so a fast turn never stalls the controls.
let blob = null;
onmessage = async ({ data }) => {
  if (data.blob) { blob = data.blob; return; }
  const { id, a, b } = data;
  try { const bmp = await createImageBitmap(blob.slice(a, b, 'image/jpeg')); postMessage({ id, bmp }, [bmp]); }
  catch (e) { postMessage({ id, error: String(e) }); }
};
