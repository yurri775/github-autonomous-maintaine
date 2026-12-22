# Validation locale du pilote

- 12 tests Python réussis sans jeton ni téléchargement de modèle. Ils
  couvrent le patch, l'idempotence, le registre, la rotation, les quotas,
  l'état, les sorties du modèle et la publication simulée.
- Les trois YAML ont été chargés et leurs blocs shell vérifiés avec
  `bash -n`. Le moteur GitHub Actions n'a pas encore exécuté ces workflows.
- Le dry-run public de `yurri775/guardloop` au commit `2022f7a` a produit un
  patch d'un seul fichier. Les vérifications d'application et d'idempotence
  ont réussi. L'audit avec découverte a duré 2,601 secondes.
- Ollama avec Qwen2.5-Coder 1.5B a obtenu un résultat conforme sur deux cas
  synthétiques sur l'environnement local. Le premier cas a échoué après
  67,846 secondes, le second a réussi en 11,128 secondes. Le modèle reste
  en évaluation et aucune capacité de publication ne dépend de sa sortie.
- Restent à vérifier sur GitHub un run du workflow central, la faisabilité
  du modèle sur runner standard et l'ouverture d'une PR depuis le workflow
  pilote après son installation dans guardloop.
