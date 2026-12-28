# Task 6: Bilingual Static Site Generator

Live website: https://YOUR-NAME.github.io/bilingual-site/

A Python program that builds the website of the fictional Nadipaar Ferry Co-operative in English and Hindi. It needs Python 3 and nothing else.

## Build it (one command)

```
python build.py
```

The pages appear in `site/en/` and `site/hi/`. To test notices on another day: `python build.py --date 2026-12-10`.

## Try the two mistakes

Copy the `content` folder and name the copy `copy`. In `copy/jetties.csv`, delete one Hindi name. In `copy/fares.csv`, change a jetty to `j99`. Then run:

```
python build.py --content copy
```

The program lists both problems and does not change the website. The tests do the same: `python -m unittest tests/test_build.py`.

## For the office

- [How to change a fare](HOW-TO-CHANGE-A-FARE.md)
- [Mistakes found in the content](content_decisions.md)

GitHub builds and publishes the site after each change, and every night just after midnight Indian time (GitHub may start a little late). GitHub can switch off the nightly run after 60 days with no changes; turn it on again in the Actions tab.

## Not included

Route pages, a separate notices page and the safety and lost-property pages. Today's notices are on the home page.
