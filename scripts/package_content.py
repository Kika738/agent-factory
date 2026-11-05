from catalog_lib import ROOT, arguments, package, selected_entries

if __name__ == '__main__':
    args = arguments('Préparer les archives des contenus sélectionnés')
    for entry in selected_entries(audience=args.audience):
        print(package(entry, ROOT / 'build' / 'downloads'))
