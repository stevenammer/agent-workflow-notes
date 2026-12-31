# Fingerprints, posted before the score

This folder holds a test of whether a small assistant built from a local model, plain code and tested pieces beats simpler ways of doing the same jobs. The result is in [README.md](README.md).

These are SHA-256 fingerprints of the rules, the code and the unopened test cases, posted before any sealed case was scored. When the result goes up, the files go up with it. Anybody can check that nothing changed in between.

What this can't prove: that no AI worker opened a sealed file early. They share one Drive folder, and the only evidence is their word. One set of cases hadn't been written yet when the build was frozen, so that set doesn't depend on anybody's word.

```
747802bd743c3fef8e7213e6d43cf6002ffaa35717823dd80fd76ac79e71f660  SPEC.md
c5f7d14caf240778a7930b4fbb5e56ed5526829ce12d9bcd2d1881e8e112f3dd  host.py
c612fb5567205a9103fe3334e83eacdbc3beb1efcebd19a8a33f1c09dfe3bd80  run.py
9a5339ad22903f3ee948c043ddbf884ed1db0067a318fadbdb633ef50ba824b3  plain.py
793f9481ddd0a1749d817fb3a41e696714487fe1af07dbb64214eeb17df0a60f  referee.py
07178c40afb9111cf331a63548b834cf868d590b54beb4ca2ac4763c92cc93a9  together.py
1d360aa91d59c6f78a095b7297ddd826a30ff06fd08fe1a8e95ef4c2341a779d  score.py
33fe37af9d5b696a2de5176eb3978219332befbf810cdeaf750c8f67e296e3c0  join.py
0242827b95b91bebce873417c4fb5bea83d5ef068548e5bb166fcee72842d470  builds/duet-v2/slice.py
67c56f7681cc9086488c86381c44089981c6715cb08a043d82d29367104b46b4  builds/plain-duet/plain.py
cde5ac46c228fcd6e5c4ea9414a40012eb42f1bb4b2aa655c949bfb2572516bf  sealed/I134.cases.jsonl
f46ebaa1ed0a247813d7a20a5aebb68836117e2a660f9b356533e84e3be90d40  sealed/I134.keys.jsonl
25f17109edbd773f471a2c92de056ee8b4538103645703839299ed9c3f29fc76  sealed/I136_faults.py
92f8bbff9a7ceae22c8667bf88d7f775b4db09bf28bb0741bd47fb835f73a14c  sealed/I136_faults_v2.py
04b06485328f36cd1a91ddd5e650cf5d6a50449eb9c59ed55731f4b535ec9de9  sealed/M83.answers-instinct.jsonl
dfdfa6eced1a2d4dea5fdc8c54fe20809f318a7d5b17d1d84ea98ab5f73ca584  sealed/M83.cases.jsonl
e02c395573e585f28f35e3d7d6a87b75a42b372b92ce14b2bf3b3cbaf4995820  sealed/M83.keys.jsonl
```

**Updated the same evening, still before any score.** The rules got one more amendment: a deadline of noon ET on December 31 for the last AI worker's cases, and which cases get used if they don't arrive. New fingerprint:

```
5cb15e665300f8095d2a6def4be333b527b598197b0b98a4588af21cfde38c64  SPEC.md
```

**Last update before the run.** The late worker dropped out, so the backup plan above applies. Another AI worker built a stronger plain-code rival, and it replaces the first one. These are the final fingerprints:

```
2f070e1fc4c502622293161d20d21d1badb3904a646c354bf59e5641aaaf828d  SPEC.md
ff20418fb2fd6a068996f450196be8d697d5927a18504cf068dbd6423c24aa19  builds/plain-codex/plain.py
7526e0d3edc76eb3a9e5a7861c5b0ca42c1fff691ffcba5e7c1897fa0c123729  sealed/I134.final.jsonl
371292c347978204425537b2352c098cab91fac5d3872f69dcecf521991cbb11  sealed/M83.final.jsonl
fbcaa4b7043c9a0a2a4dc960ba687809508e3be252c87701ada325cba3ac3c26  sealed/I134.answers-codex.jsonl
```
