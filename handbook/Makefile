SRC      := handbook.md
TMPL     := template.html
CSS      := print.css
KDP_CSS  := print-kdp.css
HTML     := proof.html
PDF      := A_New_Stoic_Handbook.pdf
KDP_PDF  := A_New_Stoic_Handbook_6x9.pdf
TITLE    := A New Stoic Handbook

.PHONY: all both html pdf kdp clean rebuild

all: pdf
both: pdf kdp
html: $(HTML)

$(HTML): $(SRC) $(TMPL)
	pandoc "$(SRC)" \
		--standalone \
		--template="$(TMPL)" \
		--toc \
		--toc-depth=2 \
		--metadata title="$(TITLE)" \
		-o "$(HTML)"

pdf: $(HTML) $(CSS)
	weasyprint --stylesheet "$(CSS)" "$(HTML)" "$(PDF)"

kdp: $(HTML) $(CSS) $(KDP_CSS)
	weasyprint --stylesheet "$(CSS)" --stylesheet "$(KDP_CSS)" "$(HTML)" "$(KDP_PDF)"

rebuild: clean both

clean:
	rm -f "$(HTML)" "$(PDF)" "$(KDP_PDF)"