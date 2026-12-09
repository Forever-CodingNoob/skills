# make                      build main.pdf from the project that main.tex includes now
# make <project>            point main.tex at <project>/main.tex, then build main.pdf
# add HANDOUT=1             build without animation: one page for each frame
# add ENGINE=xelatex        build with xelatex and bibtex in place of tectonic
# make new NAME=<deck>      start a new deck: copy example/ to <deck>/
# make list                 show the projects
# make clean                remove main.pdf and the xelatex intermediate files
PROJECTS := $(patsubst %/main.tex,%,$(wildcard */main.tex))
PROJECT ?= $(shell sed -n 's/^\\input{\(.*\)\/main}$$/\1/p' main.tex)
HANDOUT ?= 0
ENGINE ?= tectonic
HEAD := $(if $(filter 1,$(HANDOUT)),\\PassOptionsToClass{handout}{beamer}\n)

ifeq ($(ENGINE),xelatex)
COMPILE := xelatex -interaction=nonstopmode main && (bibtex main || true) && xelatex -interaction=nonstopmode main && xelatex -interaction=nonstopmode main
else
COMPILE := tectonic main.tex
endif

# write main.tex for project $(1), then build it; \deck is the deck directory, for \bibliography{\deck/reference}
define build
printf '$(HEAD)\\newcommand{\\deck}{$(1)}\n\\input{preamble}\n\\input{$(1)/main}\n' > main.tex
$(COMPILE)
endef

.PHONY: all list new clean $(PROJECTS)

all:
	$(call build,$(PROJECT))

$(PROJECTS):
	$(call build,$@)

list:
	@printf '%s\n' $(PROJECTS)

new:
	@test -n "$(NAME)" || { echo 'usage: make new NAME=<deck>'; exit 1; }
	@test ! -e "$(NAME)" || { echo '$(NAME) exists'; exit 1; }
	cp -r example "$(NAME)"

clean:
	rm -f main.pdf main.aux main.bbl main.blg main.log main.nav main.out main.snm main.toc main.vrb
