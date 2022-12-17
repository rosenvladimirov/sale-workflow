# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo.osv import expression
from odoo import fields, models, api, tools, _

from odoo.addons import decimal_precision as dp

import logging
_logger = logging.getLogger(__name__)


class ProductProperties(models.Model):
    _inherit = "product.properties"

    product_set_id = fields.Many2one('product.set', string='Product Set', change_default=True, ondelete='restrict')

    @api.multi
    def _get_type_field_properties(self):
        for field_name in self:
            if not field_name.type_field_name:
                field_name.type_field_name = field_name.type_field_target.name
            if not field_name.type_field_ttype:
                field_name.type_field_ttype = field_name.type_field_target.ttype
            if not field_name.type_field_model:
                field_name.type_field_model = field_name.type_field_target.model_id.model
            if not field_name.model_obj_id and field_name.type_field_model == 'product.product':
                field_name.model_obj_id = field_name.product_id.id
            elif not field_name.model_obj_id and field_name.type_field_model == 'product.template':
                field_name.model_obj_id = field_name.product_tmpl_id.id
            #elif not field_name.model_obj_id and field_name.type_field_model == 'product.pricelist.item':
             #   field_name.model_obj_id = field_name.pricelist_rule_id.id
            elif not field_name.model_obj_id and field_name.type_field_model == 'product.set':
                field_name.model_obj_id = field_name.product_set_id.id

    def _set_model_obj_id(self):
        for rec in self:
            if not rec.model_obj_id and rec.type_field_model == 'product.product':
                rec.model_obj_id = rec.product_id.id
            elif not rec.model_obj_id and rec.type_field_model == 'product.template':
                rec.model_obj_id = rec.product_tmpl_id.id
            elif not rec.model_obj_id and rec.type_field_model == 'product.set':
                rec.model_obj_id = rec.product_set_id.id

    @api.model
    def get_print_ids(self, print_ids, res, lines, mode=None):
        if res._name == 'stock.picking':
            res_model_id = 'picking_id'
            product_set_ids = lines.mapped('product_set_ids')
        elif res._name == 'sale.order':
            res_model_id = 'order_id'
            product_set_ids = lines.mapped('product_set_id')
        elif res._name == 'account.invoice':
            res_model_id = 'invoice_id'
            product_set_ids = lines.mapped('product_set_id')
        elif res._name == 'res.partner':
            res_model_id = 'partner_id'
            product_set_ids = False
        else:
            return False

        for r in product_set_ids:
            if print_ids:
                print_ids |= r.product_properties_ids
            else:
                print_ids = r.product_properties_ids
        # _logger.info("PRINT PROPERTIES %s(%s)" % (print_ids, product_set_ids))
        return print_ids

    @api.model
    def set_all_print_properties(self, res, lines, mode=None, default_res_model_id=False):
        print_properties = super(ProductProperties, self).\
            set_all_print_properties(res, lines, mode=mode, default_res_model_id=default_res_model_id)
        if print_properties:
            for print in print_properties:
                print[2].update({
                    'print_set': True,
                })
        return print_properties

    def _get_default_product_properties_ids(self, categ_ids, product, default=False):
        res = super(ProductProperties, self)._get_default_product_properties_ids(categ_ids, product, default=default)
        if product._name == 'product.set':
            for line in res:
                if len(line) == 3:
                    line[2].update({
                        'product_set_id': product.id,
                    })
        return res


class ProductPropertiesType(models.Model):
    _inherit = "product.properties.type"

    def _get_type_field_model_id(self):
        return [('model', 'in', ['product.product', 'product.template', 'product.pricelist.item', 'sale.order.line',
                                 'account.invoice.line', 'purchase.order.line', 'stock.move.line', 'product.set'])]

    type_field_model_id = fields.Many2one('ir.model', string='Target/Source Odoo model', domain=_get_type_field_model_id)


class ProductPropertiesCategory(models.Model):
    _inherit = "product.properties.category"

    applicability = fields.Selection(selection_add=[
            ('set', 'Product Set')])


class ProductPropertiesStatic(models.Model):
    _inherit = "product.properties.static"

    sets_line = fields.Many2many('product.set', string='Add product set', help='Add product set to expand on printing')


class ProductPropertiesPrint(models.Model):
    _inherit = "product.properties.print"

    print_set = fields.Boolean('Print on Set')

    # def get_print_properties(self, source=False):
    #     if source and source._name == 'product.set':
    #         return [x.name.id for x in self if not x.static_field and x.print_set]
    #     return [x.name.id for x in self if not x.static_field and x.print]

    def get_print_static_properties(self, source=False):
        if source and source._name == 'product.set':
            return [x.static_field for x in self if x.static_field and x.print_set]
        return [x.static_field for x in self if x.static_field and x.print]
