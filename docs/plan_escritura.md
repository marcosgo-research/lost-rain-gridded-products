# Plan de escritura (v1, 2026-12-14)

## 1. Intención
Decir a quien usa lluvia en rejilla si la pérdida de días de lluvia en las estaciones de GSOD llega al producto que usa.

**Mensaje central (una frase):**
> La pérdida de lluvia en las estaciones no seca CHIRPS de forma detectable; CPC Unified sí presenta colapsos
> graves con más frecuencia en las estaciones afectadas, aunque la prueba de que empiezan con la pérdida queda en el límite.

## 2. Lector
Persona que vigila sequías o valida modelos con CHIRPS o CPC Unified. Conoce los productos, no conoce el
problema de GSOD ni cómo entra cada estación en la mezcla.

## 3. Discurso y tono
Inglés, neutral, académico, impersonal. Los resultados nulos se dan como cotas. Se dice qué se fijó antes de ver los
resultados, qué predicción falló y qué se corrigió tras la auditoría. No se escribe "CPC es 5.5 % más seco" sin decir
que la mediana apenas cambia. No se afirma causalidad sobre el inicio de la pérdida.

## 4. Estructura
Introducción; datos; método (con reglas fijadas y cambios); resultados (qué ingiere CHIRPS, efecto medio, caídas graves,
¿empiezan con la pérdida?, pluviómetros, categorías de sequía); discusión (por qué difieren, qué hacer, límites);
disponibilidad. Tres figuras y tres tablas.

## 5. Calidad
Toda cifra sale de `results/`. Toda referencia leída al menos en la parte que se cita. Sin guiones largos. Último paso:
revisión total por Claude Fable 5.2 en `xhigh`.

## 6. Publicación
Preprint (EarthArXiv) y Zenodo, como el artículo anterior. Idioma, lugar y publicación se confirman con el autor antes
de subir nada.
