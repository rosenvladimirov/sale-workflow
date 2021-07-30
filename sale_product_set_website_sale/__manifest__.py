# Copyright 2019 dXFactory Ltd.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
{
    'name': 'Sale product set website sale',
    'category': 'Sale',
    'license': 'AGPL-3',
    'author': 'Rosen Vladimirov, '
              'BioPrint Ltd., '
              'dXFactory Ltd.',
    'version': '11.0.1.9.0',
    'website': 'https://github.com/rosenvladimirov/sale-workflow',
    'summary': "Sale product set on website e-shop",
    'depends': [
        'l10n_bg_extend', # PP version
        'hr',
        'sale_stock',
        'sale_product_set', # fixed version RV
        'website_sale',
        'website_sale_stock',
        'website_sale_extend',
        'website_menu_permission', # fixed version RV
        'partner_contact_in_several_companies',
        'portal',
        'sale',
        # 'partner_multi_relation',
    ],
    'data': [
        'data/sale_product_set_website_sale_action.xml',
        'views/website_sale_sets_template.xml',
        'views/product_set.xml',
        'views/crm_team_views.xml',
        'views/sale_order_views.xml',
        'views/report_sale_templates.xml',
        'views/sale_reports.xml',
    ],
    'demo': [
    ],
    'qweb': ['static/src/xml/*.xml'],
    'installable': True,
}
