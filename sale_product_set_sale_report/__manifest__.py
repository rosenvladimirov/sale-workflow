# Copyright 2021 Rosen Vladimirov, BioPrint Ltd.
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

{
    'name': 'Sale Product Set Sale Report',
    'summary': """
        Add product_set in sale report""",
    'version': '11.0.1.0.0',
    'license': 'AGPL-3',
    'author': 'Rosen Vladimirov, BioPrint Ltd.,Odoo Community Association (OCA)',
    'website': 'https://github.com/rosenvladimirov/sale-workflow',
    'depends': [
        'sale',
        'sale_product_set',
    ],
    'data': [
        'reports/sale_report_view.xml',
    ],
    'demo': [
    ],
}
