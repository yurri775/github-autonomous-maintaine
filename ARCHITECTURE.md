# Architecture

1. **Scheduler** sélectionne un dépôt par créneau. Le registre est revu et
   indépendant de la découverte GitHub.
2. **Audit** lit les métadonnées publiques, les PR, l'arbre et le README à un
   SHA déterminé. La présence de CI, de tests et de manifestes est un signal
   structurel, sans conclusion automatique sur leur qualité.
3. **Proposition et QA** appliquent la règle étroite de guardloop, construisent
   un diff et vérifient son application et son idempotence.
4. **Publication** utilise un workflow distinct installé dans guardloop, avec
   un job read-only et un job d'écriture. Le second revalide le SHA et la règle
   puis appelle uniquement les opérations GitHub définies par le programme.
5. **Rapports** utilisent les artefacts Actions et un tableau de bord HTML
   statique. Aucun commit n'est créé pour enregistrer l'activité.

## Moteur CPU

Le pilote retient **Ollama + Qwen2.5-Coder 1.5B** pour tester un modèle déjà
quantifié et disponible dans un conteneur CPU. Le téléchargement précède la
coupure réseau du conteneur, et les prompts de faisabilité sont synthétiques.
Le workflow impose une enveloppe de quatre CPU et 8 Go de RAM.
[Ollama Docker](https://docs.ollama.com/docker).

**llama.cpp** est une alternative pour contrôler explicitement le binaire,
le fichier GGUF, les threads et le contexte. Un comparatif sur runner devra
utiliser le même poids de modèle, le même corpus de contrôle et séparer
téléchargement, chargement, inférence et mémoire maximale. Aucun résultat de
performance comparatif n'est déduit de ces choix.
[Chargement GGUF avec llama.cpp](https://github.com/ggml-org/llama.cpp/blob/master/docs/models.md).

Une GitHub App pourrait automatiser l'écriture multi-dépôts. Elle nécessite
une installation autorisée et une clé de signature à gérer. Le pilote
privilégie un jeton natif renouvelé par GitHub et limité au dépôt hôte.
