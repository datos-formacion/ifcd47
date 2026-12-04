// Puente para el ordenador: lee sentencias en JSON por la entrada
// estándar y responde con el resultado de motor.mjs, una línea por orden.
import { PGlite, protocol } from "@electric-sql/pglite";
import { crear, ejecutar } from "./motor.mjs";
import readline from "node:readline";

const db = await crear(PGlite);
const rl = readline.createInterface({ input: process.stdin });
for await (const linea of rl) {
  const orden = JSON.parse(linea);
  let salida;
  if (orden.reiniciar) {
    await db.close();
    Object.assign(globalThis, { _db: await crear(PGlite) });
    salida = "{}";
  } else {
    salida = await ejecutar(globalThis._db ?? db, protocol, orden.sql);
  }
  process.stdout.write(salida + "\n");
}
