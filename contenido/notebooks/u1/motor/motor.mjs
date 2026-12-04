// Motor común: ejecuta una sentencia SQL en PGlite y devuelve un JSON
// normalizado (texto tal como lo envía el servidor). Lo usan el puente
// de Node (ordenador) y el cuaderno en el navegador (Pyodide).
export async function crear(PGlite) {
  const db = new PGlite();
  await db.waitReady;
  return db;
}

export async function ejecutar(db, protocol, sql) {
  const msg = protocol.serialize.query(sql);
  const r = await db.execProtocol(msg, { throwOnError: false });
  const res = { campos: [], filas: [], estado: [], error: null };
  for (const m of r.messages) {
    switch (m.name) {
      case "rowDescription":
        res.campos = m.fields.map(f => [f.name, f.dataTypeID]);
        res.filas = [];
        break;
      case "dataRow":
        res.filas.push(m.fields);
        break;
      case "commandComplete":
        res.estado.push({ etiqueta: m.text, campos: res.campos,
                          filas: res.filas });
        res.campos = []; res.filas = [];
        break;
      case "notice":
        res.estado.push({ aviso: diag(m) });
        break;
      case "error":
        res.error = diag(m);
        break;
    }
  }
  delete res.campos; delete res.filas;
  return JSON.stringify(res);
}

function diag(m) {
  return { severidad: m.severity, codigo: m.code, mensaje: m.message,
           detalle: m.detail ?? null, pista: m.hint ?? null,
           contexto: m.where ?? null };
}
