<p align="center"><img src="images/logo.png" width="220" alt="Ichor"></p>

# Ichor (Ιχώρ)

**Ελληνικά:** Η Ichor (Ιχώρ, το χρυσό αίμα των θεών) είναι η συνέχεια της [Νους](https://github.com/niko270576) και της Νους 2:
όλη η Νους, όλη η Νους 2 και όλη η Python σε μία γλώσσα, με γρήγορες συναρτήσεις σε κώδικα μηχανής, δοκιμές μέσα στο
πρόγραμμα, «ταυτόχρονα», και κώδικα Rust και Blood μέσα στο πρόγραμμα. Η ελληνική έκδοση είναι εδώ, πιο κάτω.

**English:** Ichor (the golden blood of the Greek gods) is the next step after Nous and Nous 2: all of Nous, Nous 2 and
Python in one language, with fast functions compiled to machine code, tests inside the program, concurrency, and Rust
and Blood code inside the program. The English version is in [`english/`](english/README.md).

```
ιχώρ
γρήγορη συνάρτηση διπλό(χ: ακέραιος) -> ακέραιος:
    επέστρεψε χ * 2
τύπωσε διπλό(21)
```

> **Pre-alpha.** Η Ichor αλλάζει από έκδοση σε έκδοση, όπως και η Blood που χρησιμοποιεί.
> Ichor changes from version to version, like Blood, which it uses.
>
> Ο κώδικας Rust και Blood μέσα σε ένα πρόγραμμα έχει πρόσβαση σε όλο τον υπολογιστή και δεν τον ελέγχει η ασφαλής
> εκτέλεση (`--safe`). Τρέξε μόνο προγράμματα που εμπιστεύεσαι.
> Rust and Blood code inside a program can reach the whole computer and is not checked by safe mode (`--safe`).
> Only run programs you trust.

Από τη Rust και τη [Blood](https://github.com/anomalyco/blood) πήρε ιδέες· τα μπλοκ `rust:` και `blood:` χρησιμοποιούν
τους δικούς τους compilers, που εγκαθίστανται χωριστά. / Ideas from Rust and Blood; `rust:` and `blood:` blocks use
their own compilers, installed separately.

---

## Ελληνική έκδοση

<img src="images/social-preview.png" alt="Ichor">

Η Ichor (Ιχώρ, το χρυσό αίμα των θεών) είναι η συνέχεια της Νους και της Νους 2. Ένα πρόγραμμα είναι Ichor όταν η πρώτη γραμμή γράφει `ιχώρ` (ή `ichor`). Τα προγράμματα με `νους 3` τρέχουν κι αυτά, χωρίς αλλαγές.

Όλα σε μία γλώσσα: όλη η Νους (προγράμματα, εφαρμογές, παιχνίδια, πράκτορες, μικρά νευρωνικά), όλη η Νους 2 (μεγάλα
μοντέλα AI από το μηδέν), όλη η Python και ο Claude Code, και κώδικας Rust και Blood μέσα στο πρόγραμμα. Η ταχύτητα
έρχεται από τις γρήγορες συναρτήσεις (5 ως 40 φορές πιο γρήγορες) και από τα μπλοκ Rust και Blood (εδώ περίπου 35
φορές)· ο υπόλοιπος κώδικας τρέχει όσο γρήγορα και στη Νους 2. Τι έχει:

- **κώδικας Rust και Blood**: γράψε `rust:` ή `blood:` και από κάτω τον κώδικα με εσοχή· κάθε `pub fn` γίνεται
  συνάρτηση. Θέλει τον compiler τους: `εγκατάσταση("rust")` ή `εγκατάσταση("blood")`. Δες το παράδειγμα 23
- **γρήγορες συναρτήσεις**: γράψε `γρήγορη` μπροστά από μια συνάρτηση και γίνεται κώδικας μηχανής, συνήθως 5 ως 40
  φορές πιο γρήγορη, με ελέγχους για όρια λίστας, διαίρεση με το μηδέν και πολύ μεγάλους ακέραιους
- **δοκιμές μέσα στο πρόγραμμα**, και με τυχαίες τιμές που μικραίνουν μόνες τους το παράδειγμα που αποτυγχάνει
- **ταυτόχρονα**: πολλά πράγματα μαζί, π.χ. πολλές ερωτήσεις στο AI στον χρόνο μίας
- **ταίριαξε** (Python 3.10 ή νεότερη)

Ένα πρόγραμμα είναι Ichor όταν η πρώτη γραμμή γράφει `ιχώρ`.

## Ξεκίνημα

**Windows:** διπλό κλικ στο `ichor.bat`, και μετά:

    ichor examples\19-ichor-γρήγορη.nous

**Mac και Linux:** `./ichor.sh examples/19-ichor-γρήγορη.nous` (Python 3.9 ή νεότερη, και `pip install numpy`).

Οι γρήγορες συναρτήσεις θέλουν compiler C. Σε Linux και Mac υπάρχει συνήθως· αλλιώς τρέξε μία φορά ένα πρόγραμμα με
`εγκατάσταση("γρήγορη")`. Για τα μεγάλα μοντέλα της Νους 2: μία φορά `ichor examples\18-νους2-εγκατάσταση.nous`.

## Παραδείγματα

- `1` ως `13` Νους, `14` ως `18` Νους 2
- `19` γρήγορες συναρτήσεις, `20` δοκιμές, `21` ταυτόχρονα, `22` όλα μαζί, `23` Rust και Blood

Ο πλήρης οδηγός είναι στο `NOUS.md`, με την Ichor στην ενότητα «Ichor».
