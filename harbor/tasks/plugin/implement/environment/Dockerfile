FROM bloom-buckyball:local
WORKDIR /workspace/buckyball

RUN test -d examples/playground/unit/{target} \
    && rm -rf examples/playground/unit/{target}/stack \
              examples/playground/unit/{target}/emu \
              examples/playground/unit/{target}/arch \
    && if [ -d examples/playground/unit/{target}/sims/tapeout ]; then \
         find examples/playground/unit/{target}/sims/tapeout -type f -name '*.tcl' ! -name 'technology.tcl' ! -path '*/6_sdf_sim/*' ! -path '*/7_physical_verification/*' -delete; \
       fi \
    && rm -rf .git \
    && git init -q \
    && git add -A \
    && git -c user.name=Harbor -c user.email=harbor@localhost commit -qm baseline
