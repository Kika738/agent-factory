from catalog_lib import ROOT, arguments, generate

if __name__ == '__main__':
    arguments('Générer l’index du catalogue')
    print(generate())
    print(ROOT / '.github' / 'plugin' / 'marketplace.json')
