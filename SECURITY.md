# Sécurité

- Autoriser un dépôt par revue du registre. Vérifier sa visibilité, son
  propriétaire, son statut d'archivage et son statut de fork à chaque audit.
- Le contenu des dépôts reste une donnée. Aucun texte récupéré ne devient
  une commande, un chemin d'écriture ou un paramètre de permissions.
- Le patch pilote ne peut modifier que README.md par une insertion
  prédéfinie. L'audit ne clone et n'exécute aucun fichier cible.
- Les jobs d'analyse et les tests n'ont aucune permission d'écriture. Le
  job de publication exécute uniquement le code central épinglé par SHA,
  n'exécute aucun code du dépôt cible et présente une PR brouillon.
- Vérifier le digest du conteneur et le modèle avant tout élargissement.
  Les prompts de faisabilité ne contiennent ni données privées ni secrets.
- En cas d'incident, désactiver les workflows et retirer l'autorisation de
  publication du dépôt pilote. Prévenir le propriétaire en privé et
  conserver uniquement les journaux nécessaires.
