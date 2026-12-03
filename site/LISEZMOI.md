# Site vitrine fsociety

`fsociety_site.html` : la page de présentation (3D en WebGL avec Three.js r128 depuis cdnjs).

- Publiée comme Artifact claude.ai (le fichier ne contient pas `<!doctype>`/`<html>` : l'enveloppe est ajoutée à la publication).
- Pour la voir en local : l'ouvrir dans un navigateur après l'avoir mise dans une page HTML complète.
- La 3D : un œil (globe avec veines, iris, cornée, reflet de fenêtre calculé avec le demi-vecteur lumière/caméra)
  qui suit la souris, une pluie de colonnes de caractères en profondeur, poussière rouge, logo en relief (CSS).
- Sans WebGL, un œil en CSS prend le relais. `prefers-reduced-motion` : une seule image, pas d'animation.
