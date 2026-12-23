import estilos from "./StatList.module.css";

interface Dato {
  etiqueta: string;
  valor: string;
}

/** Cifras con su etiqueta, en rejilla que se adapta al ancho. */
export function StatList({ datos }: { datos: Dato[] }) {
  return (
    <div className={estilos.rejilla}>
      {datos.map((d) => (
        <div key={d.etiqueta} className={estilos.dato}>
          <span className={estilos.valor}>{d.valor}</span>
          <span className={estilos.etiqueta}>{d.etiqueta}</span>
        </div>
      ))}
    </div>
  );
}
