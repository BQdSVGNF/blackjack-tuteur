# Site vitrine fsociety (menu 12)

- `index.html` : la page complète, ouverte par fsociety (menu **12 · Site fsociety**) dans le navigateur par défaut.
- `three.min.js` : Three.js r128 (licence MIT, voir `LICENSE-three.txt`), inclus pour que la 3D marche **hors ligne**.
  Les polices viennent de Google Fonts : hors ligne, le navigateur prend des polices système.
- La 3D : un œil (globe avec veines, iris, cornée, reflet de fenêtre placé avec le demi-vecteur lumière/caméra)
  qui suit la souris, une pluie de colonnes de caractères en profondeur, poussière rouge, logo en relief (CSS),
  cartes et terminal inclinés en 3D, cube 3D. Sans WebGL : un œil en CSS. `prefers-reduced-motion` : une image fixe.
- La même page est publiée en Artifact claude.ai : pour republier, retirer `<!doctype>`/`<html>`/`<head>`/`<body>`
  (ajoutés à la publication) et remettre `https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js`.
