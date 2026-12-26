FROM bloom-buckyball:local
WORKDIR /workspace/buckyball

RUN test -d examples/playground/integration/{target} \
    && rm -rf .git \
    && git init -q \
    && printf 'target/\n' >> .git/info/exclude \
    && git add -A \
    && git -c user.name=Harbor -c user.email=harbor@localhost commit -qm baseline
