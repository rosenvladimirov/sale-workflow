# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

{
    'name': 'Sale Order Product set Lot Selection',
    'version': '11.0.1.0.0',
    'category': 'Sales Management',
    'author': "Rosen Vladimirov, "
              "BioPrint Ltd., "
              "Odoo Community Association (OCA), ",
    'website': 'https://github.com/rosenvladimirov/sale-workflow',
    'license': 'AGPL-3',
    'depends': [
        'sale_product_set',
        'sale_order_lot_selection',
    ],
    'data': [
        'views/product_set.xml',
        'wizard/product_set_add.xml',
    ],
    'demo': [
    ],
    'installable': True,
}
