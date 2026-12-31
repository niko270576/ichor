<p align="center"><img src="images/logo.png" width="220" alt="Ichor"></p>

# Ichor (Ιχώρ)

**Ελληνικά:** Η Ichor (Ιχώρ, το χρυσό αίμα των θεών) είναι η συνέχεια της [Νους](https://github.com/niko270576) και της Νους 2:
όλη η Νους, όλη η Νους 2 και όλη η Python σε μία γλώσσα, με γρήγορες συναρτήσεις σε κώδικα μηχανής, δοκιμές μέσα στο
πρόγραμμα, «ταυτόχρονα», και κώδικα Rust και Blood μέσα στο πρόγραμμα. Ξεκίνα από τον φάκελο [`ichor/`](ichor/README.md).

**English:** Ichor (the golden blood of the Greek gods) is the next step after Nous and Nous 2: all of Nous, Nous 2 and
Python in one language, with fast functions compiled to machine code, tests inside the program, concurrency, and Rust
and Blood code inside the program. Start with [`ichor-english/`](ichor-english/README.md).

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
