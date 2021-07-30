# Copyright 2019 dXFactory Ltd.
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

from odoo.osv import expression
from odoo import fields, models, api, tools, _

from odoo.addons import decimal_precision as dp

import logging
_logger = logging.getLogger(__name__)


class ProductSet(models.Model):
    _name = 'product.set'
    _inherit = ['product.set', 'website.seo.metadata', 'website.published.mixin']

    session = fields.Char(help="Website session identifier where this product was set.")
    website_id = fields.Many2one('website', required=False, default=lambda self: self.env['res.config.settings'].website_id.id)
    website_published = fields.Boolean(default=True)

    @api.model
    def _rm_from_set(self, product_set, product=False):
        if product_set and product:
            pset_line = product_set.set_lines.search([('product_set_id', '=', product_set.id), ('product_id', '=', product.id)])
            if pset_line and product_set.state == 'draft':
                pset_line.unlink()
        elif not product_set.set_lines.mapped('id'):
            product_set.state = 'draft'
            product_set.unlink()
        elif product_set and not product:
            product_set.state = 'draft'
            product_set.unlink()
        return product_set and product_set.id or False

    @api.model
    def _add_to_set(self, product_id, product_set_id, partner, pricelist_id=False, currency_id=False, website_id=False, price=None):
        product = self.env['product.product'].browse(product_id)
        product_set = self.env['product.set'].browse(product_set_id)

        if partner and product:
            fp = self.env['account.fiscal.position'].get_fiscal_position(partner.id,
                                                                    partner.address_get(['delivery', 'invoice'])[
                                                                        'delivery']) or self.env[
                'account.fiscal.position'].get_fiscal_position(partner.id, partner.id)
            if not product_set:
                product_set = self.env['product.set'].search([("partner_id", "=", partner.id), ('state', '=', 'draft')], limit=1)
            if product_set and product_set.state == 'draft':
                old_products = product_set.set_lines.search([('product_set_id', '=', product_set.id), ('product_id', '=', product.id)], limit=1)
                #_logger.info("product new _____________ %s:%s" % (new_products and new_products.product_id.name or new_products, product_set and product_set.name or product_set))
                if old_products:
                    for old_product in old_products:
                        old_product.quantity = old_product.quantity + 1.0
                else:
                    res = product_set.write({
                        'set_lines': [(0, False, {'product_id': product.id, 'product_uom': self.env.context.get('uom') or product.uom_id.id, 'quantity': 1.0})],
                    })
            else:
                sequence_code = self.env['ir.sequence'].sudo().next_by_code('product.set')
                product_set = product_set.create({
                    'name': "SET-%s" % sequence_code,
                    'code': sequence_code,
                    'partner_id': partner.id,
                    'set_lines': [(0, False, {'product_id': product.id, 'product_uom': self.env.context.get('uom') or product.uom_id.id, 'quantity': 1.0})],
                    'currency_id': currency_id and currency_id or pricelist_id and pricelist_id.currency_id or False,
                    'pricelist_id': pricelist_id and pricelist_id or (partner.property_product_pricelist and partner.property_product_pricelist.id or False),
                    'fiscal_position_id': fp.id,
                    'website_id': website_id,
                })
        return product_set and product_set.id or None

    @api.model
    def current(self, limit=100, offset=False, search=''):
        """Get all sets items that belong to current user or session,
        filter products that are unpublished."""
        self = self.sudo()
        partner_id = self.env.user.partner_id.parent_id and self.env.user.partner_id.parent_id.id or self.env.user.partner_id.id
        if self._context.get("display_product_set_opened", False):
            return self.search(["|",
                    ("partner_id", "=", partner_id),
                    ('partner_id', '!=', False),
                    ("state", "=", "draft"),
                    ], limit=limit, offset=offset, order="state asc").filtered("active")
        domain = []
        if search:
            for srch in search.split(" "):
                domain += ['|', ('code', 'ilike', srch), ('name', 'ilike', srch)]
        domain += ['|', ("partner_id", "=", partner_id), ('partner_id', '!=', False)]
        return self.search(domain, limit=limit, offset=offset).filtered("active").sorted(key=lambda r: (r.name, r.code))

    @api.model
    def product_set_count(self, search=''):
        domain = []
        partner_id = self.env.user.partner_id.parent_id and self.env.user.partner_id.parent_id.id or self.env.user.partner_id.id
        if search:
            for srch in search.split(" "):
                domain += ['|', ('code', 'ilike', srch), ('name', 'ilike', srch)]
        domain += ['|', ("partner_id", "=", partner_id), ('partner_id', '!=', False)]
        # _logger.info("SEARCH %s:%s" % (search, domain))
        return self.sudo().search_count(domain)

    @api.model
    def current_set_products(self):
        partner_id = self.env.user.partner_id.parent_id and self.env.user.partner_id.parent_id.id or self.env.user.partner_id.id
        return self.sudo().search([
            ('active', '=', True),
            ("state", "=", "draft"),
            '|', ("partner_id", "=", partner_id), ('partner_id', '!=', False)
            ])

    @api.model
    def _join_current_user_and_session(self):
        """Assign all dangling session wishlisted products to user."""
        session_wishes = self.search([
            ("session", "=", self.env.user.current_session),
            ("partner_id", "=", False),
        ])
        partner_wishes = self.search([
            ("partner_id", "=", self.env.user.partner_id.id),
        ])
        partner_products = partner_wishes.mapped("product_id")
        # Remove session products already present for the user
        duplicated_wishes = session_wishes.filtered(lambda wish: wish.product_id <= partner_products)
        session_wishes -= duplicated_wishes
        duplicated_wishes.unlink()
        # Assign the rest to the user
        session_wishes.write({
            "partner_id": self.env.user.partner_id.id,
            "session": False,
        })

    @api.model
    def _garbage_collector(self, *args, **kwargs):
        """Remove wishlists for unexisting sessions."""
        self.search([
            ("create_date", "<", fields.Datetime.to_string(datetime.now() - timedelta(weeks=kwargs.get('wishlist_week', 5)))),
            ("partner_id", "=", False),
        ]).unlink()
