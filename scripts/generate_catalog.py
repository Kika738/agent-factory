from catalog_lib import ROOT, arguments, generate

if __name__ == '__main__':
    args = arguments('Générer l’index du catalogue')
    print(generate(audience=args.audience))
    print(ROOT / '.github' / 'plugin' / 'marketplace.json')
